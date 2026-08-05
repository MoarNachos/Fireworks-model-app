"""Test case CRUD (evaluation set)."""

import sqlite3

from fastapi import APIRouter, HTTPException

from .. import database as db
from ..schemas import TestCase

router = APIRouter(prefix="/api/test-cases", tags=["test-cases"])


@router.get("")
def list_cases() -> list[TestCase]:
    return db.list_test_cases()


@router.post("", status_code=201)
def create_case(tc: TestCase) -> TestCase:
    if tc.id is not None:
        raise HTTPException(400, "id must be null for create; use PUT to update")
    try:
        tc.id = db.upsert_test_case(tc)
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"a test case named '{tc.name}' already exists")
    return tc


@router.put("/{case_id}")
def update_case(case_id: int, tc: TestCase) -> TestCase:
    if db.get_test_case(case_id) is None:
        raise HTTPException(404, "test case not found")
    tc.id = case_id
    try:
        db.upsert_test_case(tc)
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"a test case named '{tc.name}' already exists")
    return tc


@router.delete("/{case_id}", status_code=204)
def delete_case(case_id: int) -> None:
    if db.get_test_case(case_id) is None:
        raise HTTPException(404, "test case not found")
    db.delete_test_case(case_id)
