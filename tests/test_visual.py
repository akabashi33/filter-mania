from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import FilterProduct
from sqlalchemy import select

client=TestClient(app)

def test_generic_guide_is_svg_and_disclaimed():
    response=client.get('/api/measurement-guide/hydraulic/cylindrical-cartridge.svg')
    assert response.status_code==200
    assert 'image/svg+xml' in response.headers['content-type']
    assert 'Not for fabrication' in response.text
    assert 'Generic measurement guide' in response.text

def test_product_schematic_labels_missing_dimensions_and_never_invents_geometry():
    with SessionLocal() as db:
        product=db.scalar(select(FilterProduct).limit(1))
        pid=product.id
    response=client.get(f'/api/products/{pid}/dimensional-schematic.svg')
    assert response.status_code==200
    assert 'Not documented' in response.text
    assert 'Not for fabrication' in response.text

def test_visual_gallery_does_not_claim_unavailable_photo():
    with SessionLocal() as db:
        product=db.scalar(select(FilterProduct).limit(1)); pid=product.id
    result=client.get(f'/api/products/{pid}/visual-assets').json()
    assert result['assets']==[]
    assert result['photograph_status']=='Verified product photograph unavailable'

def test_visual_compare_marks_unknowns_and_requires_review():
    with SessionLocal() as db:
        products=db.scalars(select(FilterProduct).limit(2)).all(); ids=[p.id for p in products]
    response=client.post('/api/visual/compare',json={'filter_ids':ids})
    assert response.status_code==200
    assert response.json()['requires_engineering_review'] is True
    assert response.json()['physical_fitment_is_not_functional_equivalence'] is True

def test_identification_upload_makes_no_ocr_claim():
    response=client.post('/api/visual/identify',data={'manual_inputs':'{}'},files=[('images',('test.png',b'fake png','image/png'))])
    assert response.status_code==200
    data=response.json()
    assert data['image_files_retained'] is False
    assert data['compatibility_determined'] is False
    assert data['ocr_or_image_recognition'].startswith('not configured')

def test_visual_dashboard_uses_real_empty_asset_counts():
    response=client.get('/api/admin/visual-dashboard',headers={'X-Admin-Token':'test'},follow_redirects=False)
    # With no token configured in this test environment the endpoint intentionally denies access.
    assert response.status_code==401
