from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Category, Product, ProductImage, ProductVariant, User
from app.schemas import CategoryCreate, CategoryOut, ProductCreate, ProductOut
from app.security import require_roles

router = APIRouter(prefix="/api", tags=["catalog"])


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Annotated[Session, Depends(get_db)]):
    return list(db.scalars(select(Category)))


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    _: Annotated[User, Depends(require_roles("ADMIN", "SELLER"))],
    db: Annotated[Session, Depends(get_db)],
):
    cat = Category(**payload.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("/products", response_model=list[ProductOut])
def list_products(
    db: Annotated[Session, Depends(get_db)],
    category_id: int | None = None,
    brand: str | None = None,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    stmt = select(Product).options(selectinload(Product.variants), selectinload(Product.images))
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if brand:
        stmt = stmt.where(Product.brand == brand)
    if q:
        stmt = stmt.where(Product.title.ilike(f"%{q}%"))
    stmt = stmt.offset(offset).limit(limit)
    return list(db.scalars(stmt))


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Annotated[Session, Depends(get_db)]):
    stmt = (
        select(Product)
        .options(selectinload(Product.variants), selectinload(Product.images))
        .where(Product.product_id == product_id)
    )
    product = db.scalar(stmt)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    seller: Annotated[User, Depends(require_roles("SELLER", "ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    product = Product(
        seller_id=seller.user_id,
        category_id=payload.category_id,
        title=payload.title,
        brand=payload.brand,
        description=payload.description,
        specifications=payload.specifications,
    )
    db.add(product)
    db.flush()

    created_variants: list[ProductVariant] = []
    for v in payload.variants:
        variant = ProductVariant(product_id=product.product_id, **v.model_dump())
        db.add(variant)
        created_variants.append(variant)
    db.flush()

    for img in payload.images:
        variant_id = img.variant_id
        if variant_id is None and created_variants:
            variant_id = None
        db.add(ProductImage(product_id=product.product_id, **img.model_dump()))

    db.commit()
    return get_product(product.product_id, db)
