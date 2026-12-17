from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.schemas import ToolRequest
from app.registry import TOOL_REGISTRY
from app.errors import ToolError
from app.datastore import store, LOCK


app = FastAPI(
    title="Alcovia AI Agent Tools",
    description="Secure backend tools for Alcovia AI Assistant",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "message": "Alcovia AI Agent Tools API is running"
    }


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    return_error = ToolError(
        "invalid_request",
        "Invalid request body."
    )

    from fastapi.responses import JSONResponse

    return JSONResponse(content=return_error.to_dict())


@app.get("/tools")
def discover_tools():
    return [{"name": name, "description": tool["description"], "parameters": tool["schema"].model_json_schema(by_alias=True)} for name, tool in TOOL_REGISTRY.items()]


@app.post("/reset")
def reset():
    with LOCK:
        store.reset()
    return {"ok": True, "data": {}}


@app.post("/tools/{tool_name}")
def call_tool(tool_name: str, request: ToolRequest):

    try:
        tool = TOOL_REGISTRY.get(tool_name)

        if tool is None:
            raise ToolError(
                "not_found",
                "Tool does not exist."
            )

        validated_args = tool["schema"](**request.args)

        with LOCK:
            result = tool["function"](
                request.caller_id, request.role, validated_args
            )

        return {
            "ok": True,
            "data": result
        }

    except ToolError as error:
        return error.to_dict()

    except ValidationError:
        return ToolError(
            "invalid_request",
            "Invalid tool arguments."
        ).to_dict()