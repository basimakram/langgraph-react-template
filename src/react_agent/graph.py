"""Minimal ReAct agent graph with a single calculator tool."""

from datetime import datetime, timezone
from typing import Dict, List, Literal, cast

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph
from langgraph.prebuilt import ToolNode

from src.react_agent.configuration import Configuration
from src.react_agent.state import InputState, State
from src.react_agent.tools import TOOLS
from src.react_agent.utils import load_chat_model


async def call_model(state: State, config: RunnableConfig) -> Dict[str, List[AIMessage]]:
    """Single model step that can optionally call tools."""
    configuration = Configuration.from_runnable_config(config)

    # Bind calculator tool
    model = load_chat_model(configuration.model).bind_tools(TOOLS)

    system_message = configuration.system_prompt.format(
        system_time=datetime.now(tz=timezone.utc).isoformat()
    )

    response = cast(
        AIMessage,
        await model.ainvoke(
            [{"role": "system", "content": system_message}, *state.messages], config
        ),
    )

    # If this is the last step and the model still wants tools, stop with apology
    if state.is_last_step and response.tool_calls:
        return {
            "messages": [
                AIMessage(
                    id=response.id,
                    content="Sorry, I could not complete the calculation in the allowed steps.",
                )
            ]
        }

    return {"messages": [response]}


def route_model_output(state: State) -> Literal["__end__", "tools"]:
    """If the last AI message has tool calls, route to tools; otherwise end."""
    last_message = state.messages[-1]
    if not isinstance(last_message, AIMessage):
        raise ValueError(
            f"Expected AIMessage in output edges, but got {type(last_message).__name__}"
        )
    return "__end__" if not last_message.tool_calls else "tools"


# Build minimal graph
builder = StateGraph(State, input=InputState, config_schema=Configuration)

builder.add_node(call_model)
builder.add_node("tools", ToolNode(TOOLS))

builder.add_edge("__start__", "call_model")
builder.add_conditional_edges("call_model", route_model_output)
builder.add_edge("tools", "call_model")

graph = builder.compile(
    interrupt_before=[],
    interrupt_after=[],
)
graph.name = "Minimal ReAct Agent"
