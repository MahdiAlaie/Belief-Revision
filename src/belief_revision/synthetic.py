from __future__ import annotations
import random
from dataclasses import dataclass
from .logic import And, Formula, Implies, Not, Var

@dataclass(frozen=True, slots=True)
class SyntheticInstance:
    base: tuple[Formula, ...]
    new_information : Formula
    seed: int
    blocks: int
    chain_length: int


def make_chain_instance (
        *,
        blocks: int = 2,
        chain_length: int = 2,
        seed: int = 0,
) -> SyntheticInstance:
    if blocks < 1 :
        raise ValueError("blocks must be at least 1.")
    if chain_length < 1: 
        raise ValueError("chain length must be at least 1.")

    rng = random.Random(seed)
    base: list[Formula] = []
    endpoint: list[Formula] = []
    for block in range(blocks):
        atoms = [Var(f"p{block}_{step}") for step in range(chain_length + 1)]
        base.append(atoms[0])
        base.extend(Implies(atoms[index], atoms[index+1]) for index in range(chain_length))
        endpoint.append(Not(atoms[-1]))

    rng.shuffle(base)
    rng.shuffle(endpoint)
    new_information: Formula = endpoint[0]
    for formula in endpoint[1:]:
        new_information = And(new_information, formula)
    return SyntheticInstance(tuple(base), new_information, seed, blocks, chain_length)
