from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Category, Product, ProductImage, ProductVariant, User
from app.schemas import CategoryCreate, CategoryOut, ProductCreate, ProductOut
from app.security import require_roles

router = APIRouter(prefix="/api", tags=["catalog"])

DbSession = Annotated[Session, Depends(get_db)]
SellerOrAdmin = Annotated[User, Depends(require_roles("SELLER", "ADMIN"))]


# ---------- helpers ----------

def _product_query():
    """Base query that loads a product together with its variants and images."""
    return select(Product).options(
        selectinload(Product.variants),
        selectinload(Product.images),
    )


def _get_product_or_404(db: Session, product_id: int) -> Product:
    product = db.scalar(_product_query().where(Product.product_id == product_id))
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


# ---------- categories ----------

@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: DbSession):
    return list(db.scalars(select(Category)))


@router.post(
    "/categories",
    response_model=CategoryOut,
    status_code=status.HTTP_201_CREATED,
)
def create_category(payload: CategoryCreate, _: SellerOrAdmin, db: DbSession):
    category = Category(**payload.model_dump())
    db.add(category)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Category already exists")
    db.refresh(category)
    return category


# ---------- products ----------

@router.get("/products", response_model=list[ProductOut])
def list_products(
    db: DbSession,
    category_id: int | None = None,
    brand: str | None = None,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    stmt = _product_query()
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if brand:
        stmt = stmt.where(func.lower(Product.brand) == brand.lower())
    if q:
        # autoescape stops "%" and "_" typed by the user acting as wildcards
        stmt = stmt.where(Product.title.icontains(q, autoescape=True))

    # a stable order is required, otherwise offset/limit pages can overlap
    stmt = stmt.order_by(Product.product_id).offset(offset).limit(limit)
    return list(db.scalars(stmt))


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: DbSession):
    return _get_product_or_404(db, product_id)


@router.post(
    "/products",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
)
def create_product(payload: ProductCreate, seller: SellerOrAdmin, db: DbSession):
    if db.get(Category, payload.category_id) is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Category does not exist")

    try:
        product = Product(
            seller_id=seller.user_id,
            category_id=payload.category_id,
            title=payload.title,
            brand=payload.brand,
            description=payload.description,
            specifications=payload.specifications,
        )
        db.add(product)
        db.flush()  # generates product.product_id

        variants = [
            ProductVariant(product_id=product.product_id, **v.model_dump())
            for v in payload.variants
        ]
        db.add_all(variants)
        db.flush()  # generates the variant ids

        valid_variant_ids = {v.variant_id for v in variants}
        images = []
        for img in payload.images:
            if img.variant_id is not None and img.variant_id not in valid_variant_ids:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    detail=f"Image refers to unknown variant {img.variant_id}",
                )
            images.append(ProductImage(product_id=product.product_id, **img.model_dump()))
        db.add_all(images)

        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Product could not be saved")

    return _get_product_or_404(db, product.product_id)
