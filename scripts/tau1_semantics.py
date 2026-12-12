"""Restore tau-bench (2024) tool semantics inside tau2-bench, for replaying 2024 runs.

tau2-bench changed one airline tool: update_reservation_flights now sets the reservation's cabin to the
requested cabin ("This was missing from original TauBench", tau2 tools.py). In tau-bench the stored cabin
did not change. Importing this module patches the tau2 tool so that the stored cabin keeps its previous
value, which is what the 2024 agents observed in their own logs. Nothing else is changed.
"""
from tau2.domains.airline.tools import AirlineTools

_orig = AirlineTools.update_reservation_flights


def _update_reservation_flights_tau1(self, reservation_id, *args, **kwargs):
    res = self._get_reservation(reservation_id)
    old_cabin = res.cabin
    out = _orig(self, reservation_id, *args, **kwargs)
    res.cabin = old_cabin
    if hasattr(out, "cabin"):
        out.cabin = old_cabin
    return out


# keep the tool registration metadata of the original function
for attr in dir(_orig):
    if attr.startswith("__tool") or attr.startswith("__mutates"):
        setattr(_update_reservation_flights_tau1, attr, getattr(_orig, attr))
_update_reservation_flights_tau1.__doc__ = _orig.__doc__
_update_reservation_flights_tau1.__name__ = _orig.__name__
_update_reservation_flights_tau1.__wrapped__ = _orig
AirlineTools.update_reservation_flights = _update_reservation_flights_tau1
