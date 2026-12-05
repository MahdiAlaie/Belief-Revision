from __future__ import annotations
import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Mapping
from .logic import Formula, variables

@dataclass(frozen=True, slots=True)
class SharedVariableGraph:

    nodes: tuple[Formula,...]
    edges : tuple [tuple[Formula, ...]]

    def degrees(self) -> dict[Formula, int]:
        result = {node : 0 for node in self.nodes}
        for left, right in self.edges:
            result[left] += 1
            result[right] += 1

        return result

    def degree_centralities(self) -> dict[Formula , float]:
        degree = self.degrees()
        denominator = max(len(self.nodes)-1, 1)
        return {node: degree[node] / denominator for node in self.nodes}

def shared_varibale_graph(base: tuple[Formula, ...] | list[Formula]) -> SharedVariableGraph:
    nodes = tuple(base)
    if len(set(nodes)) != len(nodes):
        raise ValueError("Belief base formulas must be structurally unique.")
    atom_sets = [variables(formula) for formula in nodes]
    edges: list[tuple[Formula,Formula]] = []
    for left_index , left in enumerate(nodes):
        for right_index  in range(left_index + 1 , len(nodes)):
            if atom_sets[left_index] & atom_sets[right_index]:
                edges.append((left, nodes[right_index]))
    return SharedVariableGraph(nodes, tuple(edges))


def degree_centrality_costs(
        base: tuple[Formula,...] | list[Formula],
        lambda_value: int | float | Decimal = 1,
)-> dict[Formula, Decimal]:

    try:
        lam = float(lambda_value)
    except (TypeError, ValueError) as exc:
        raise ValueError(" lambda value must be a finite non-negativenuber.")
    if not math.isfinite(lam) or lam < 0:
        raise ValueError(" lambda value must be a finite non-negativenuber.") 

    graph = shared_varibale_graph(base)
    centrality = graph.degree_centralities()
    costs: dict[Formula, Decimal] = {}
    for formula in graph.nodes:
        exponent = lam * centrality[formula]
        try:
            numeric_cost = math.exp(exponent)
        except OverflowError as exc:
            raise ValueError(" lambda value is too large and causes cost overflow.") from exc
        costs[formula] = Decimal(str(numeric_cost))
    return costs

def format_formula_mapping( mapping: Mapping[Formula, object]) -> dict[str, object]:
    return {str(formula): value for formula , value in mapping.items()}
