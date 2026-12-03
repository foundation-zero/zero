import jwt

SUPPORTED_ROLES = {"captain", "engineer", "first_officer", "crew", "guest"}


def generate_jwt(roles: str, jwt_secret: str) -> str:
    unique_roles = set(roles.split(","))
    roles_list = list(unique_roles)

    if unsupported_roles := (unique_roles - SUPPORTED_ROLES):
        raise ValueError(
            f"Roles {unsupported_roles} are not supported. Supported roles are: {', '.join(SUPPORTED_ROLES)}"
        )

    claims = {
        "x-hasura-default-role": "crew",
        "x-hasura-allowed-roles": roles_list,
    }

    return jwt.encode(
        {"https://hasura.io/jwt/claims": claims},
        jwt_secret,
        algorithm="HS256",
    )
