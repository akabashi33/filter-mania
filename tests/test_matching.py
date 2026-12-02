import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.matching import compare_specs, normalize_part_number

client = TestClient(app)

def test_normalization_keeps_search_key_only():
    assert normalize_part_number("00-ab 12/3") == "00AB123"
    assert "00-ab 12/3" != normalize_part_number("00-ab 12/3")

def test_empty_database_search_does_not_invent_products():
    response = client.get("/api/search", params={"q": "UNREAL-PART-000"})
    assert response.status_code == 200
    assert response.json()["results"] == []
    assert response.json()["unmatched"] is True

def test_hydraulic_comparison_warns_about_test_method():
    result = compare_specs("hydraulic", {"micron_rating": 10}, {"micron_rating": 10})
    assert result["classification"] == "candidate"
    assert result["engineering_approval_required"] is True
    assert any("Beta-ratio" in warning for warning in result["technical_warnings"])

def test_water_comparison_warns_dimensions_are_insufficient():
    result = compare_specs("water-process", {"length": 10}, {"length": 10})
    assert result["engineering_approval_required"] is True
    assert result["missing_information"]
    assert result["technical_warnings"]

@pytest.mark.parametrize("category", ["air", "oil-lubrication", "fuel-diesel", "hydraulic", "water-process"])
def test_category_comparison_never_auto_verifies(category):
    result = compare_specs(category, {}, {})
    assert result["classification"] == "candidate"
    assert result["engineering_approval_required"]
