def success_response(data=None, message: str | None = None):
    response = {
        "success": True,
    }

    if message is not None:
        response["message"] = message

    if data is not None:
        response["data"] = data

    return response