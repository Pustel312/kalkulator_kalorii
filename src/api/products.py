from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.auth import get_current_user
from src.core.math_core import (
    calculate_calories,
    calculate_components_macro,
    calculate_standard_portion,
)
from src.database.products import (
    change_product_visibility,
    create_component,
    create_product,
    delete_product,
    load_components,
    load_products,
    load_products_by_id,
    load_private_products_by_id,
    load_products_by_type,
    search_products,
    update_product,
    get_recipe,
    create_recipe,
    create_recipe_step
)
from src.database.session import get_db
from src.enums import ProductType
from src.models import User
from src.schemas import (
    ProductComponentResult,
    ProductCreate,
    ProductCreateComposed,
    ProductResponse,
    ProductUpdate,
    ProductRecipeCreate,
    ProductRecipeResponse,
    ProductRecipeStepCreate
)

router = APIRouter()

# # # # # # # # # # # # # # # # # # # # # # # # PRODUCTS # # # # # # # # # # # # # # # # # # # # # # # #


@router.post("/products", tags=["Products"], response_model=ProductResponse)
def create_product_endpoint(
    product: ProductCreate,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    factor = calculate_standard_portion(product.weight)
    protein = product.protein * factor
    fat = product.fat * factor
    carbs = product.carbs * factor
    calculated_calories = calculate_calories(
        protein=protein, fat=fat, carbohydrates=carbs
    )
    try:
        created_product = create_product(
            session=session,
            name=product.name,
            owner_id=current_user.id,
            product_type=product.type,
            protein=protein,
            fat=fat,
            carbs=carbs,
            calories=calculated_calories,
        )
        if created_product is None:
            session.rollback()
            raise HTTPException(
                status_code=409, detail="Active product with this name already exists"
            )
        session.commit()
        return created_product
    except HTTPException:
        raise
    except Exception:
        session.rollback()
        raise


@router.get("/products", tags=["Products"], response_model=list[ProductResponse])
def get_products(
    session: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    products = load_products(session, current_user.id)
    return products


@router.get("/products", tags=["Products"], response_model=list[ProductResponse])
def get_products_by_type_endpoint(
    type: ProductType,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    products = load_products_by_type(type, session, current_user.id)
    return products


@router.get("/products/search", tags=["Products"], response_model=list[ProductResponse])
def search_products_endpoint(
    phrase: str,
    type: ProductType = ProductType.dish,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    products = search_products(type, session, phrase, current_user.id)
    return products


@router.patch(
    "/products/{product_id}", tags=["Products"], response_model=ProductResponse
)
def update_product_endpoint(
    product_id: int,
    product_update: ProductUpdate,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        updated_product = update_product(
            session, product_id, product_update, current_user.id
        )
        if updated_product is None:
            raise HTTPException(status_code=404, detail="Product not found")
        if updated_product is False:
            raise HTTPException(
                status_code=409, detail="Active product with this name already exists"
            )
        session.commit()
        return updated_product
    except Exception:
        session.rollback()
        raise


@router.delete("/products/{product_id}", tags=["Products"])
def delete_products_endpoint(
    product_id: int,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        deleted = delete_product(session, product_id, current_user.id)

        if not deleted:
            raise HTTPException(status_code=404, detail="Product not found")
        session.commit()
        return {"status": "ok", "message": "Product is deleted"}
    except Exception:
        session.rollback()
        raise


@router.patch("/products/{product_id}/visibility", tags=["Products"])
def change_product_visibility_endpoint(
    product_id: int,
    is_global: bool,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        updated_product = change_product_visibility(
            session=session,
            product_id=product_id,
            is_global=is_global,
            owner_id=current_user.id,
        )

        if updated_product is False:
            raise HTTPException(status_code=404, detail="Product not found")
        if updated_product is None:
            raise HTTPException(
                status_code=409, detail="Product contains private components"
            )
        if updated_product == "global_name_conflict":
            raise HTTPException(
                status_code=409, detail="Global product with this name already exists"
            )

        session.commit()
        return updated_product
    except Exception:
        session.rollback()
        raise


# # # # # # # # # # # # # # # # # # # # # # # # COMPONENTS # # # # # # # # # # # # # # # # # # # # # # # #


@router.post("/components/composed", tags=["Components"])
def create_composed_product_endpoint(
    product: ProductCreateComposed,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    product_ids = [component.product_id for component in product.components]
    product_list = load_components(session, product_ids, current_user.id)
    if not product_list:
        raise HTTPException(status_code=404, detail="One or more components not found")
    macros = calculate_components_macro(
        product_list=product_list, components=product.components
    )
    try:
        created_product = create_product(
            session=session,
            owner_id=current_user.id,
            name=product.name,
            product_type=product.type,
            protein=macros["protein"],
            fat=macros["fat"],
            carbs=macros["carbs"],
            calories=macros["calories"],
        )
        if not created_product:
            session.rollback()
            raise HTTPException(
                status_code=409, detail="Active product with this name already exists"
            )

        for component in product.components:
            create_component(
                session=session,
                parent_product_id=created_product.id,
                component_product_id=component.product_id,
                weight=component.weight,
            )
        session.commit()
        return created_product
    except HTTPException:
        raise
    except Exception:
        session.rollback()
        raise


@router.get(
    "/products/{product_id}/details",
    response_model=ProductComponentResult,
    tags=["Components"],
)
def get_composed_product_details(
    product_id: int,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    product = load_products_by_id(session, product_id, current_user.id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    components = product.components
    component_list = []
    for component in components:
        weight = component.weight
        component_product = component.component_product
        component_data = {
            "product_id": component_product.id,
            "name": component_product.name,
            "weight": weight,
        }
        component_list.append(component_data)
    return {"id": product.id, "name": product.name, "components": component_list}


# # # # # # # # # # # # # # # # # # # # # # # # RECIPES # # # # # # # # # # # # # # # # # # # # # # # #


@router.post("/recipes", response_model=ProductRecipeResponse, status_code=201, tags=["Recipes"])
def create_recipe_endpoint(
    recipe: ProductRecipeCreate,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    #Zabezpieczenie przed nieistniejącym produktem.
    product = load_private_products_by_id(
        session=session,
        product_id=recipe.product_id,
        owner_id=current_user.id
    )
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    #Produkt istnieje ale nie spełnia wymagań, tutaj: nie posiada składników.
    if not product.components:
        raise HTTPException(
            status_code=422,
            detail="Product must contain ingredients"
        )
    #Zabezpieczenie przed już istniejącym przepisem.
    existing_recipe = get_recipe(session, recipe.product_id)
    if existing_recipe:
        raise HTTPException(status_code=409, detail="Recipe already exists!")
    try:
        new_recipe = create_recipe(
            session=session,
            product_id=recipe.product_id,
            description=recipe.description,
            servings=recipe.servings,
        )

        for step_number, step in enumerate(recipe.recipe_steps, start=1):
            create_recipe_step(
                session=session,
                recipe_id = new_recipe.id,
                step_number=step_number,
                instruction=step.instruction,
                duration_seconds=step.duration_seconds,
            )
        session.commit()
        return new_recipe
    except Exception:
        session.rollback()
        raise