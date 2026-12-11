from datetime import datetime, timezone
from itertools import count

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field


app = FastAPI(title="프라다 댓글 관리 API")

PRODUCT_NAME = "프라다"
PRODUCT_PRICE = 2_000_000


class CommentCreate(BaseModel):
    author: str = Field(min_length=1, max_length=50)
    content: str = Field(min_length=1, max_length=500)
    rating: int = Field(ge=1, le=5)


class CommentUpdate(BaseModel):
    author: str | None = Field(default=None, min_length=1, max_length=50)
    content: str | None = Field(default=None, min_length=1, max_length=500)
    rating: int | None = Field(default=None, ge=1, le=5)


class Comment(BaseModel):
    id: int
    product_name: str = PRODUCT_NAME
    product_price: int = PRODUCT_PRICE
    author: str
    content: str
    rating: int = Field(ge=1, le=5)
    created_at: datetime
    updated_at: datetime


comments: dict[int, Comment] = {}
next_comment_id = count(1)


@app.get("/")
def read_product():
    return {
        "product_name": PRODUCT_NAME,
        "product_price": PRODUCT_PRICE,
        "comment_count": len(comments),
    }


@app.post("/comments", response_model=Comment, status_code=status.HTTP_201_CREATED)
def create_comment(payload: CommentCreate):
    now = datetime.now(timezone.utc)
    comment = Comment(
        id=next(next_comment_id),
        author=payload.author,
        content=payload.content,
        rating=payload.rating,
        created_at=now,
        updated_at=now,
    )
    comments[comment.id] = comment
    return comment


@app.get("/comments", response_model=list[Comment])
def read_comments():
    return sorted(comments.values(), key=lambda comment: comment.id)


@app.get("/comments/{comment_id}", response_model=Comment)
def read_comment(comment_id: int):
    comment = comments.get(comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="댓글을 찾을 수 없습니다.")
    return comment


@app.patch("/comments/{comment_id}", response_model=Comment)
def update_comment(comment_id: int, payload: CommentUpdate):
    comment = comments.get(comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="댓글을 찾을 수 없습니다.")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=422, detail="수정할 내용을 입력해 주세요.")

    updated_comment = comment.model_copy(
        update={**updates, "updated_at": datetime.now(timezone.utc)}
    )
    comments[comment_id] = updated_comment
    return updated_comment


@app.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(comment_id: int):
    if comment_id not in comments:
        raise HTTPException(status_code=404, detail="댓글을 찾을 수 없습니다.")
    del comments[comment_id]
