import json
import secrets
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE_URL = "http://127.0.0.1:8000"

suffix = secrets.token_hex(4)
password = secrets.token_urlsafe(24)


def request(method, path, data=None, token=None):

    headers = {
        "Content-Type": "application/json"
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = Request(
        BASE_URL + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method=method
    )

    try:
        with urlopen(req, timeout=15) as response:
            return response.status, json.loads(response.read())

    except HTTPError as error:
        return error.code, json.loads(error.read())


def check(name, actual, expected):

    if actual != expected:
        raise AssertionError(
            f"{name}: expected {expected}, received {actual}"
        )

    print(f"PASS: {name}")


def register_manager(company):

    email = f"{company}-{suffix}@example.com"

    status, user = request(
        "POST",
        "/auth/register",
        {
            "organization_name": f"{company} Demo",
            "full_name": f"{company} Manager",
            "email": email,
            "password": password
        }
    )

    check(f"Register {company}", status, 201)

    status, result = request(
        "POST",
        "/auth/login",
        {
            "email": email,
            "password": password
        }
    )

    check(f"Login {company}", status, 200)

    return result["access_token"]


def create_rep(company, token):

    email = f"rep-{company}-{suffix}@example.com"

    status, rep = request(
        "POST",
        "/representatives/",
        {
            "full_name": f"{company} Representative",
            "email": email,
            "password": password,
            "territory": "Bengaluru",
            "specialization": "Oncology",
            "product_expertise": ["Diagnostics"],
            "customer_segments": ["Hospital"],
            "experience_years": 3,
            "max_workload": 25
        },
        token
    )

    check(f"Create {company} representative", status, 201)

    return rep["id"], email


def main():

    print("\n=== TENANT ISOLATION TESTS ===\n")

    token_a = register_manager("Nova")
    token_b = register_manager("Zenith")

    rep_a, email_a = create_rep("Nova", token_a)
    rep_b, email_b = create_rep("Zenith", token_b)

    status, reps = request(
        "GET",
        "/representatives/",
        token=token_a
    )

    check("Manager A can list representatives", status, 200)

    check(
        "Manager A sees only own representative",
        {rep["id"] for rep in reps},
        {rep_a}
    )

    status, reps = request(
        "GET",
        "/representatives/",
        token=token_b
    )

    check("Manager B can list representatives", status, 200)

    check(
        "Manager B sees only own representative",
        {rep["id"] for rep in reps},
        {rep_b}
    )

    status, _ = request(
        "PATCH",
        f"/representatives/{rep_b}/availability",
        {"is_available": False},
        token_a
    )

    check("Cross-organization update blocked", status, 404)

    status, _ = request(
        "PATCH",
        f"/representatives/{rep_a}/availability",
        {"is_available": False},
        token_a
    )

    check("Own representative update allowed", status, 200)

    status, _ = request(
        "GET",
        "/dashboard/admin",
        token=token_a
    )

    check("Manager cannot access admin dashboard", status, 403)

    status, _ = request(
        "GET",
        "/representatives/"
    )

    check("Unauthenticated access blocked", status, 401)

    status, result = request(
        "POST",
        "/auth/login",
        {
            "email": email_a,
            "password": password
        }
    )

    check("Representative login", status, 200)

    rep_token = result["access_token"]

    status, _ = request(
        "GET",
        "/representatives/",
        token=rep_token
    )

    check("Representative cannot manage team", status, 403)

    status, _ = request(
        "GET",
        "/dashboard/representative",
        token=rep_token
    )

    check("Representative dashboard access", status, 200)

    print("\nALL SECURITY TESTS PASSED!")


if __name__ == "__main__":
    main()