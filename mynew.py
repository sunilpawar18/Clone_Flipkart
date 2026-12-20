from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Category, Product, ProductImage, ProductVariant, User
from app.schemas import CategoryCreate, CategoryOut, ProductCreate, ProductOut
from app.security import require_roles

router = APIRouter(prefix="/api", tags=["catalog"])

DbSession = Annotated[Session, Depends(get_db)]


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _load_product(db: Session, product_id: int) -> Product | None:
    stmt = (
        select(Product)
        .options(
            selectinload(Product.variants),
            selectinload(Product.images),
        )
        .where(Product.product_id == product_id)
    )
    return db.scalar(stmt)


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: DbSession) -> list[Category]:
    stmt = select(Category).order_by(Category.category_id)
    return list(db.scalars(stmt))


@router.post(
    "/categories",
    response_model=CategoryOut,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    payload: CategoryCreate,
    _: Annotated[User, Depends(require_roles("ADMIN", "SELLER"))],
    db: DbSession,
) -> Category:
    category = Category(**payload.model_dump())
    db.add(category)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category already exists or violates constraints",
        ) from exc
    db.refresh(category)
    return category


@router.get("/products", response_model=list[ProductOut])
def list_products(
    db: DbSession,
    category_id: int | None = None,
    brand: str | None = None,
    q: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Product]:
    stmt = (
        select(Product)
        .options(
            selectinload(Product.variants),
            selectinload(Product.images),
        )
        .order_by(Product.product_id.desc())
    )

    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if brand:
        stmt = stmt.where(Product.brand == brand.strip())
    if q and q.strip():
        pattern = f"%{_escape_like(q.strip())}%"
        stmt = stmt.where(Product.title.ilike(pattern, escape="\\"))

    stmt = stmt.offset(offset).limit(limit)
    return list(db.scalars(stmt))


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: DbSession) -> Product:
    product = _load_product(db, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return product


@router.post(
    "/products",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    payload: ProductCreate,
    seller: Annotated[User, Depends(require_roles("SELLER", "ADMIN"))],
    db: DbSession,
) -> Product:
    category_exists = db.scalar(
        select(Category.category_id).where(Category.category_id == payload.category_id)
    )
    if category_exists is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )

    product_data = payload.model_dump(exclude={"variants", "images"})
    product = Product(seller_id=seller.user_id, **product_data)
    db.add(product)
    db.flush()

    variants = [
        ProductVariant(product_id=product.product_id, **v.model_dump())
        for v in payload.variants
    ]
    if variants:
        db.add_all(variants)

    images = [
        ProductImage(product_id=product.product_id, **img.model_dump())
        for img in payload.images
    ]
    if images:
        db.add_all(images)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid product data or reference (check variant_id / SKU uniqueness)",
        ) from exc

    loaded = _load_product(db, product.product_id)
    if loaded is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Product could not be reloaded after creation",
        )
    return loaded
