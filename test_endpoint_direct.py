import urllib.request
import urllib.parse
import json

def test_endpoint():
    service_name = "Spa bébé"
    encoded_name = urllib.parse.quote(service_name)
    url = f"http://127.0.0.1:8000/api/questionnaires/for-service/{encoded_name}"
    
    print(f"Service: {service_name}")
    print(f"Encoded: {encoded_name}")
    print(f"URL: {url}")
    
    try:
        with urllib.request.urlopen(url) as response:
            data = json.loads(response.read().decode())
            print(f"Status: 200")
            print(f"Response: {json.dumps(data, indent=2)}")
    except urllib.error.HTTPError as e:
        print(f"Status: {e.code}")
        print(f"Error: {e.read().decode()}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_endpoint()
