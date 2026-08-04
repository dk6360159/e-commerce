from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.features.cart.schemas import ApplyCouponRequest, CartItemCreate, CartItemUpdate, CartRead, WishlistCreate, WishlistRead
from app.schemas.common import MessageResponse
from app.features.cart.service import CartService, WishlistService

cart_router = APIRouter(prefix="/cart", tags=["Cart"])
wishlist_router = APIRouter(prefix="/wishlist", tags=["Wishlist"])


@cart_router.post("/items", response_model=CartRead, status_code=status.HTTP_201_CREATED)
def add_cart_item(payload: CartItemCreate, user: CurrentUser, db: Session = Depends(get_db)):
    return CartService(db).add_item(user, payload)


@cart_router.put("/items/{item_id}", response_model=CartRead)
def update_cart_item(item_id: str, payload: CartItemUpdate, user: CurrentUser, db: Session = Depends(get_db)):
    return CartService(db).update_item(user, item_id, payload)


@cart_router.delete("/items/{item_id}", response_model=CartRead)
def remove_cart_item(item_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    return CartService(db).remove_item(user, item_id)


@cart_router.get("", response_model=CartRead)
def view_cart(user: CurrentUser, db: Session = Depends(get_db)):
    return CartService(db).get_cart(user)


@cart_router.post("/apply-coupon", response_model=CartRead)
def apply_coupon(payload: ApplyCouponRequest, user: CurrentUser, db: Session = Depends(get_db)):
    return CartService(db).apply_coupon(user, payload)


@wishlist_router.post("", response_model=WishlistRead, status_code=status.HTTP_201_CREATED)
def add_wishlist(payload: WishlistCreate, user: CurrentUser, db: Session = Depends(get_db)):
    return WishlistService(db).add(user, payload.product_id)


@wishlist_router.get("", response_model=list[WishlistRead])
def list_wishlist(user: CurrentUser, db: Session = Depends(get_db)):
    return WishlistService(db).list(user)


@wishlist_router.delete("/{wishlist_id}", response_model=MessageResponse)
def delete_wishlist(wishlist_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    WishlistService(db).delete(user, wishlist_id)
    return {"message": "Wishlist item deleted"}
