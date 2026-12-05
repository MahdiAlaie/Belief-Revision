from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from itertools import combinations
from typing import Mapping, Literal
from .logic import Formula, is_satisfiable

class UnsatisfiableInputError(ValueError):
    """Raised when the new information is contradictory by itself."""

class InconsistentBeliefBaseError(ValueError):
    """Raised when th initial belief base is already inconsistent."""

def _subsets(items: tuple[Formula, ...]):
    """Yeild every subset in increasing-cardinality, stable input order."""
    for size in range(len(items) + 1):
        yield from combinations(items , size)

def _validate_base(base: tuple[Formula, ...]):
    if len(set(base)) != len(base):
        raise ValueError("Belief-base formulas must be structurally uniqe in this prototype.")

def _validated_kernels(
        items: tuple[Formula, ...],
        kernels: tuple[tuple[Formula, ...], ...] | list[tuple[Formula, ...]],
) -> tuple[frozenset[Formula], ...]:
    base_set = frozenset(items)
    result: list[frozenset[Formula]] = []
    seen: set[frozenset[Formula]] = set()
    for kernel in kernels:
        kernel_set = frozenset(kernel)
        if not kernel_set:
            raise ValueError("An empty conflict kernel means the input is unsatisfiable by itself.")
        if len(kernel_set) != len(kernel):
            raise ValueError("A conflict kernel cannot contain duplicate formulas.")
        if not kernel_set <= base_set:
            raise ValueError("Every kernel must be a subset of the supplied belief base.")
        if kernel_set not in seen:
            seen.add(kernel_set)
            result.append(kernel_set)
    return tuple(result)

def _normalize_costs(
        items: tuple[Formula, ...],
        costs: Mapping[Formula, int | float | Decimal] | None,
) -> dict[Formula, Decimal]:
   normalized: dict[Formula, Decimal] = {}
   for formula in items:
        supplied = (costs or {}).get(formula, 1)
        try:
            cost = Decimal(str(supplied))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"Deletion cost for {formula} must be numeric; got {supplied!r}.") from exc
        if not cost.is_finite() or cost <= 0:
            raise ValueError(f"Deletion cost for {formula} must be finite and positive; got {supplied!r}.")
        normalized[formula] = cost
   return normalized

def conflict_kernels(
        base: tuple[Formula,...] | list[Formula],
        new_information: Formula,
)-> tuple[tuple[Formula,...],...]:

    items = tuple(base)
    _validate_base(items)

    if not is_satisfiable(items):
        raise InconsistentBeliefBaseError(
            "The initial belief base is inconsistent; repairing old conflict is out of scope."
        )

    if not is_satisfiable((new_information,)):
        raise UnsatisfiableInputError(
            "New information is incosistent by itself; no belief deletion can repair it."
        )

    kernels : list[tuple[Formula,...]] = []
    kernel_sets: list[frozenset[Formula]] = []

    for candidate in _subsets(items):
        candidate_set = frozenset(candidate)
        if any(kernel <= candidate_set for kernel in kernel_sets):
            continue
        if not is_satisfiable(candidate + (new_information,)):
            kernels.append(candidate)
            kernel_sets.append(candidate_set)

    return tuple(kernels)


def minimum_hitting_sets(
        base: tuple[Formula,...] | list[Formula],
        kernels: tuple[tuple[Formula,...],...] | list[tuple[Formula,...]],
        costs: Mapping[Formula, int | float | Decimal] | None = None,
)-> tuple[tuple[Formula,...],...]:

    items = tuple(base)
    _validate_base(items)
    kernel_sets = _validated_kernels(items, kernels)
    raw_costs = _normalize_costs(items, costs)
    
    if not kernel_sets:
        return ((),)

    relevant = tuple( formula for formula in items if any(formula in k for k in kernel_sets))
    best_cost: Decimal| None = None
    best_sets: list[tuple[Formula, ...]] = []

    for deletion in _subsets(relevant):
        deletion_set  =frozenset(deletion)
        if not all (deletion_set & kernel for kernel in kernel_sets):
            continue
        total = sum((raw_costs[formula] for formula in deletion), Decimal("0"))
        if best_cost is None or total < best_cost:
            best_cost = total
            best_sets = [deletion]
        elif total == best_cost:
            best_sets.append(deletion)

    if not best_sets:
        raise RuntimeError("No hitting set exists for a non-empty family of finite kernels.")
    return tuple(best_sets)

def minimum_hitting_sets_branch_and_bound(
        base: tuple[Formula, ... ] | list[Formula],
        kernels: tuple[tuple[Formula, ...], ...]| list[tuple[Formula, ...]],
        costs: Mapping[Formula, int | float | Decimal] | None = None

) -> tuple[tuple[Formula, ...], ...]:

    items = tuple(base)
    _validate_base(items)
    kernel_set = _validated_kernels(items, kernels)
    raw_costs = _normalize_costs(items, costs)
    
    if not kernel_set:
        return ((),)

    order = {formula: index for index, formula in enumerate(items)}
    best_cost: Decimal | None = None
    best_sets: set[frozenset[Formula]] = set()
    visited: set[frozenset[Formula]] = set()

    def total_cost(selected: frozenset[Formula]) -> Decimal:
        return sum((raw_costs[formula] for formula in selected), Decimal("0"))

    def lower_bound(uncovered: list[frozenset[Formula]]) -> Decimal:
        packed: list[frozenset[Formula]] = []
        bound = Decimal("0")
        candidates = sorted(
            uncovered,
            key= lambda kernel:(
            len(kernel),
            min(raw_costs[formula] for formula in kernel),
            tuple(sorted(order[formula] for formula in kernel)),
            ),
        )
        for kernel in candidates:
            if all(not (kernel & earlier) for earlier in packed):
                packed.append(kernel)
                bound += min(raw_costs[formula] for formula in kernel)
        return bound

    def search( selected: frozenset[Formula]) -> None:
        nonlocal best_cost, best_sets
        if selected in visited:
            return
        visited.add(selected)
        current_cost = total_cost(selected)
        if best_cost is not None and current_cost > best_cost:
            return

        uncovered = [kernel for kernel in kernel_set if not (kernel & selected)]
        if not uncovered:
            if best_cost is None or current_cost < best_cost:
                best_cost = current_cost
                best_sets = {selected}
            elif current_cost == best_cost:
                best_sets.add(selected)
            return

        if best_cost is not None and current_cost + lower_bound(uncovered) > best_cost:
            return

        chosen = min(
            uncovered,
            key = lambda kernel:(
                len(kernel),
                min(raw_costs[formula] for formula in kernel),
                tuple(sorted(order[formula] for formula in kernel)),
            ),
        )
        for formula in sorted(chosen, key= lambda f: (raw_costs[f], order[f])):
            search(selected | frozenset((formula,)))

    search(frozenset())
    if not best_sets:
        raise RuntimeError("No hitting set exists for a non-empty family of finite kernels.")

    ordered_sets = sorted(
        best_sets,
        key= lambda chosen: (len(chosen), tuple(order[f] for f in items if f in chosen)),

    )
    return tuple(tuple(formula for formula in items if formula in chosen) for chosen in ordered_sets)


@dataclass(frozen= True, slots= True)
class RevisionResult:

     kernels: tuple[tuple[Formula,...],...]
     optimal_deletions : tuple[tuple[Formula,...],...]
     outputs: tuple[tuple[Formula,...],...]


def exact_revision(
        base: tuple[Formula, ...] | list[Formula],
        new_information: Formula,
        costs: Mapping[ Formula, int| float| Decimal] | None = None,
        *,
        solver: Literal["enumeration", "branch-and-bound"] = "enumeration",
) -> RevisionResult:

    items = tuple(base)
    _validate_base(items)
    kernels = conflict_kernels ( items , new_information)
    if solver == "enumeration":
        deletions = minimum_hitting_sets(items, kernels, costs)
    elif solver == "branch-and-bound":
        deletions = minimum_hitting_sets_branch_and_bound(items, kernels, costs)

    else:
        raise ValueError("solver must be 'enumaration' or 'branch-and-bound.")


    outputs: list[tuple[Formula, ...]] = []
    for deletion in deletions:
        deleted = frozenset(deletion)
        remaining = tuple(formula for formula in items if formula not in deleted)
        output = remaining if new_information in remaining else remaining + (new_information,)
        if not is_satisfiable(output):
            raise AssertionError("Internal error: returned revision is inconsistent.")
        outputs.append(output)
    return RevisionResult(kernels, deletions, tuple(outputs))