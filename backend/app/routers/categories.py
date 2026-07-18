"""CRUD de categorías/subcategorías (árbol de 2 niveles)."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.deps import DbDep, PinDep, UserDep
from app.models import Category
from app.schemas import CategoryCreate, CategoryNode, CategoryOut, CategoryUpdate

router = APIRouter(prefix="/api/categories", tags=["categories"], dependencies=[PinDep])


@router.get("", response_model=list[CategoryNode])
def list_categories(db: DbDep, _user: UserDep, include_archived: bool = False):
    stmt = select(Category)
    if not include_archived:
        stmt = stmt.where(Category.is_archived.is_(False))
    cats = db.scalars(stmt.order_by(Category.name)).all()

    parents = [c for c in cats if c.parent_id is None]
    nodes: list[CategoryNode] = []
    for parent in parents:
        node = CategoryNode.model_validate(parent)
        node.children = [
            CategoryOut.model_validate(c) for c in cats if c.parent_id == parent.id
        ]
        nodes.append(node)
    return nodes


@router.post("", response_model=CategoryOut, status_code=201)
def create_category(payload: CategoryCreate, db: DbDep, _user: UserDep):
    if payload.parent_id is not None:
        parent = db.get(Category, payload.parent_id)
        if parent is None or parent.parent_id is not None:
            raise HTTPException(status_code=400, detail="Categoría padre inválida.")
        # Subcategoría hereda el tipo del padre
        payload.type = parent.type
    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.put("/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, payload: CategoryUpdate, db: DbDep, _user: UserDep):
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Categoría no encontrada.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(category, field, value)
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=204)
def archive_category(category_id: int, db: DbDep, _user: UserDep):
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Categoría no encontrada.")
    category.is_archived = True
    # Archivar también las subcategorías
    for child in db.scalars(select(Category).where(Category.parent_id == category_id)).all():
        child.is_archived = True
    db.commit()
