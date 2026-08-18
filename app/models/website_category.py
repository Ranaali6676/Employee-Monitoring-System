from sqlalchemy import Column, Integer, String

from app.core.database import Base


class WebsiteCategory(Base):

    __tablename__ = "website_categories"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    website = Column(
        String,
        unique=True,
        nullable=False
    )

    category = Column(
        String,
        nullable=False
    )