"""Bounded graph runtime. LangGraph is the ECS default; native explicitly opt-in for regression tests."""
import os
from typing_extensions import TypedDict
ENGINE=os.getenv('GRAPH_ENGINE','langgraph')
class State(TypedDict):
    plan:list[str]
    cursor:int
    results:list[dict]
    errors:list[dict]
    final:dict
    memory:str
async def execute(initial, plan_node, specialist_node, finish_node):
    def route(s): return 'specialist' if s['cursor']<len(s['plan']) else 'finish'
    if ENGINE=='native':
        state=dict(initial); state.update(await plan_node(state))
        while route(state)=='specialist': state.update(await specialist_node(state))
        state.update(await finish_node(state)); return state
    if ENGINE!='langgraph': raise ValueError('Unknown graph engine')
    from langgraph.graph import StateGraph, START, END
    g=StateGraph(State)
    g.add_node('plan',plan_node); g.add_node('specialist',specialist_node); g.add_node('finish',finish_node)
    g.add_edge(START,'plan'); g.add_conditional_edges('plan',route,{'specialist':'specialist','finish':'finish'}); g.add_conditional_edges('specialist',route,{'specialist':'specialist','finish':'finish'}); g.add_edge('finish',END)
    return await g.compile().ainvoke(initial,config={'recursion_limit':12})
