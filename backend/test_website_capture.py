import json
import uuid

from getpass import getpass
from urllib.request import Request, urlopen
from urllib.error import HTTPError


URL = (
    "http://127.0.0.1:8000"
    "/integrations/website/inquiries"
)

api_key = getpass("Enter website integration key: ")

inquiry = {
    "event_id": str(uuid.uuid4()),
    "company_name": "Apollo Demo Hospital",
    "contact_name": "Demo Procurement Officer",
    "email": "purchase@example.com",
    "city": "Bengaluru",
    "state": "Karnataka",
    "inquiry_text": (
        "We are interested in oncology diagnostic "
        "equipment and would like a quotation for "
        "our hospital."
    )
}


def submit(key):

    request = Request(
        URL,
        data=json.dumps(inquiry).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Website-Key": key
        },
        method="POST"
    )

    try:

        with urlopen(request, timeout=15) as response:

            print("Status:", response.status)
            print(response.read().decode())

    except HTTPError as error:

        print("Status:", error.code)
        print(error.read().decode())


print("\nTEST 1: Automatic website capture")
submit(api_key)

print("\nTEST 2: Repeated webhook delivery")
submit(api_key)

print("\nTEST 3: Invalid integration key")
submit("invalid-test-key")