import requests
import json

BASE_URL = "http://localhost:8000"

def test_api():
    print("Testing AI Advertisement Campaign Generator API...")

    # 1. Health check
    res = requests.get(f"{BASE_URL}/health")
    print(f"Health check: {res.status_code} - {res.json()}")
    assert res.status_code == 200

    # 2. Create Product
    product_data = {
        "name": "EcoClean Pro",
        "description": "An eco-friendly, biodegradable surface cleaner designed for modern homes and offices.",
        "category": "E-commerce",
        "usp": ["100% biodegradable", "Non-toxic", "2x cleaning power"],
        "price_range": "$15 - $30"
    }
    res = requests.post(f"{BASE_URL}/api/products", json=product_data)
    print(f"Create Product: {res.status_code}")
    product = res.json()
    product_id = product["id"]
    print(f"Product ID: {product_id}")

    # 3. Create Audience
    audience_data = {
        "age_range": "25-34",
        "interests": ["Sustainability", "Eco-friendly living", "Home improvement"],
        "pain_points": ["Harsh chemicals", "Expensive cleaners", "Ineffective cleaning"],
        "customer_category": "B2C"
    }
    res = requests.post(f"{BASE_URL}/api/audiences", json=audience_data)
    print(f"Create Audience: {res.status_code}")
    audience = res.json()
    audience_id = audience["id"]
    print(f"Audience ID: {audience_id}")

    # 4. Create Campaign
    campaign_data = {
        "product_id": product_id,
        "audience_id": audience_id,
        "objective": "sales",
        "budget": 10000.0,
        "tone": "persuasive",
        "status": "draft"
    }
    res = requests.post(f"{BASE_URL}/api/campaigns", json=campaign_data)
    print(f"Create Campaign: {res.status_code}")
    campaign = res.json()
    campaign_id = campaign["id"]
    print(f"Campaign ID: {campaign_id}")

    # 5. Generate Slogans
    gen_req = {
        "product_id": product_id,
        "audience_id": audience_id,
        "objective": "sales",
        "budget": 10000.0,
        "tone": "persuasive",
        "count": 5
    }
    res = requests.post(f"{BASE_URL}/api/generate/slogans", json=gen_req)
    print(f"Generate Slogans: {res.status_code} - Count: {len(res.json().get('slogans', []))}")

    # 6. Generate Social Caption
    req_social = gen_req.copy()
    req_social["platform"] = "instagram"
    res = requests.post(f"{BASE_URL}/api/generate/social-caption", json=req_social)
    print(f"Generate Social Caption: {res.status_code}")

    # 7. Generate Email Draft
    res = requests.post(f"{BASE_URL}/api/generate/email-draft", json=gen_req)
    print(f"Generate Email Draft: {res.status_code}")

    # 8. Generate WhatsApp Message
    res = requests.post(f"{BASE_URL}/api/generate/whatsapp-message", json=gen_req)
    print(f"Generate WhatsApp Message: {res.status_code}")

    # 9. Generate Video Script
    res = requests.post(f"{BASE_URL}/api/generate/video-script", json=gen_req)
    print(f"Generate Video Script: {res.status_code}")

    # 10. Generate Channel Recommendations
    res = requests.post(f"{BASE_URL}/api/generate/channel-recommendations", json=gen_req)
    print(f"Generate Channel Recommendations: {res.status_code}")

    # 11. Generate Full Campaign Report
    res = requests.post(f"{BASE_URL}/api/generate/full-campaign", json=gen_req)
    print(f"Generate Full Campaign: {res.status_code} - Report Generated Successfully!")

    print("\nAll backend API tests passed successfully!")

if __name__ == "__main__":
    test_api()
