from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    ForeignKey,
    JSON,
    UniqueConstraint
)

from database import Base


# 1. Users Table

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)

    city = Column(String, nullable=False)
    address = Column(String, default="")
    lat = Column(Float)
    lng = Column(Float)

    diet = Column(String, default="veg")
    allergens = Column(JSON, default=list)
    budget = Column(Integer, default=500)


# 2. Restaurants Table

class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)
    cuisine = Column(String, nullable=False)
    description = Column(String)

    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean)
    price_band = Column(Integer)


# 3. Dishes Table

class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String, primary_key=True)

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False)
    jain_friendly = Column(Boolean)
    spice_level = Column(Integer)
    allergens = Column(JSON, nullable=False)
    price = Column(Integer)
    prep_minutes = Column(Integer)
    rating = Column(Float)


# 4. Cart Items Table

class CartItem(Base):
    __tablename__ = "cart_items"

    __table_args__ = (
        UniqueConstraint("user_id", "dish_id"),
    )

    id = Column(Integer, primary_key=True)

    user_id = Column(
        String,
        ForeignKey("users.id"),
        nullable=False
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(Integer, default=1)


# 5. Confirmations Table

class Confirmation(Base):
    __tablename__ = "confirmations"

    id = Column(String, primary_key=True)

    user_id = Column(
        String,
        ForeignKey("users.id"),
        nullable=False
    )

    cart_snapshot = Column(JSON, nullable=False)
    total = Column(Integer, nullable=False)
    expires_at = Column(Float, nullable=False)

    used = Column(Boolean, default=False)
    requires_second_approval = Column(Boolean, default=False)
    second_approved = Column(Boolean, default=False)


# 6. Orders Table

class Order(Base):
    __tablename__ = "orders"

    id = Column(String, primary_key=True)

    user_id = Column(
        String,
        ForeignKey("users.id"),
        nullable=False
    )

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    total = Column(Integer)
    address = Column(String)
    status = Column(String, default="PLACED")
    eta_minutes = Column(Integer)
    created_at = Column(Float)


# 7. Order Items Table

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)

    order_id = Column(
        String,
        ForeignKey("orders.id"),
        nullable=False
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable=False
    )

    dish_name = Column(String)
    quantity = Column(Integer)
    price = Column(Integer)