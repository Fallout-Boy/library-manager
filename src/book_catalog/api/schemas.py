"""Pydantic schemas: формат JSON запитів і відповідей API."""

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from book_catalog.domain.value_objects import ISBN, MAX_YEAR, MIN_YEAR


def _check_isbn(value: str | None) -> str | None:
    if value is None:
        return None
    return ISBN(value).value  # контрольна цифра перевіряється value object з ЛР4


class AuthorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200, examples=["Іван Франко"])

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("name must not be blank")
        return value.strip()


class AuthorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300, examples=["Захар Беркут"])
    author: str = Field(
        min_length=1,
        max_length=200,
        description="Ім'я автора; створюється, якщо його немає",
        examples=["Іван Франко"],
    )
    year: int = Field(ge=MIN_YEAR, le=MAX_YEAR, examples=[2018])
    pages: int = Field(gt=0, examples=[224])
    isbn: str | None = Field(default=None, examples=["9786175850237"])

    _isbn = field_validator("isbn")(_check_isbn)


class BookUpdate(BaseModel):
    """PATCH: передаються лише поля, які потрібно змінити."""

    title: str | None = Field(default=None, min_length=1, max_length=300)
    year: int | None = Field(default=None, ge=MIN_YEAR, le=MAX_YEAR)
    pages: int | None = Field(default=None, gt=0)
    isbn: str | None = None

    _isbn = field_validator("isbn")(_check_isbn)

    @model_validator(mode="after")
    def at_least_one_field(self) -> "BookUpdate":
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")
        return self


class BookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author_id: int
    author: str
    year: int
    pages: int
    isbn: str | None


class BookStatistics(BaseModel):
    books: int
    average_pages: float
    largest_book: BookRead | None


class AuthorSummary(BaseModel):
    author: AuthorRead
    books: int
    total_pages: int
    average_pages: float


class ErrorResponse(BaseModel):
    detail: str


class HealthStatus(BaseModel):
    status: str
    environment: str
    version: str
    database: str
