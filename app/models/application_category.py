from sqlalchemy import Column, Integer, String

from app.core.database import Base


class ApplicationCategory(Base):

    __tablename__ = "application_categories"


    id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    application_name = Column(
        String,
        unique=True,
        nullable=False
    )


    category = Column(
        String,
        nullable=False
    )