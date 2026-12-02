import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.matching import compare_specs, normalize_part_number

client = TestClient(app)

@pytest.mark.parametrize("query,expected", [
    ("P566660", "Donaldson"), ("PR3087", "Parker"), ("HC2206FKS6H", "Pall"),
    ("0110D010BN4HC", "HYDAC"), ("23457-52221", "TCM"), ("2345752221", "TCM"),
    ("HY 9238", "SF-Filter")])
def test_case_study_parts_are_searchable(query, expected):
    response = client.get("/api/search", params={"q": query})
    assert response.status_code == 200
    assert any(expected == item["manufacturer"] for item in response.json()["results"])

def test_hyphen_and_space_insensitive_reverse_lookup():
    data = client.get("/api/search", params={"q":"HC2206FKS6H"}).json()
    record = data["results"][0]
    assert any(ref["product"]["manufacturer"] == "Donaldson" for ref in record["cross_references"])
    assert data["results"][0]["cross_references"][0]["verification_status"] == "needs_evidence"

def test_equipment_model_returns_unverified_application_lead():
    data = client.get("/api/search", params={"q":"TCM FG20N7"}).json()
    assert data["equipment_leads"]
    assert data["equipment_leads"][0]["verification_status"] == "unverified"

def test_community_part_is_not_promoted_to_product():
    data = client.get("/api/search", params={"q":"25597-60301"}).json()
    assert data["community_leads"]
    assert data["results"] == []

def test_normalization_keeps_search_key_only():
    assert normalize_part_number("00-ab 12/3") == "00AB123"
    assert "00-ab 12/3" != normalize_part_number("00-ab 12/3")

def test_hydraulic_comparison_warns_about_test_method():
    result = compare_specs("hydraulic", {"micron_rating": 10}, {"micron_rating": 10})
    assert result["classification"] == "candidate" and result["engineering_approval_required"]
    assert any("Beta-ratio" in warning for warning in result["technical_warnings"])

@pytest.mark.parametrize("category", ["air","oil-lubrication","fuel-diesel","hydraulic","water-process"])
def test_category_comparison_never_auto_verifies(category):
    assert compare_specs(category,{}, {})["engineering_approval_required"]
