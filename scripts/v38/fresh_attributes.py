"""Join score-only tags to the same clip and source order as fresh, sealed predictions.

Keep the incoming roster digest for verification, and a separate digest of the
canonical order for every downstream column. Never reconstruct a source from
a clip identifier. No numerical inference or access to recordings on the host.
"""
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from .attribute_panel import AttributePanel, schema, verify_rows
from .panel_join import digest, require, roster_hash


@dataclass(frozen=True)
class SourceOrder:
    keys: tuple
    sources: tuple
    incoming: str
    canonical: str


def canonical_order(keys, sources, expected):
    """Keep each (clip, source) pair intact during sorting, including opaque IDs."""
    require(roster_hash(keys, sources) == expected, 'input membership or order')
    by_id = dict(zip(keys, sources, strict=True))
    order = sorted(by_id)
    aligned = [by_id[k] for k in order]
    return SourceOrder(tuple(order), tuple(aligned), expected, roster_hash(order, aligned))


@dataclass(frozen=True)
class Cohort:
    index: SourceOrder
    arms: tuple
    direct: tuple
    choices: MappingProxyType
    signature: str

    @property
    def order(self):
        return self.index.keys

    def endpoints(self, name, signature):
        require(self.signature == signature and name in self.arms, 'unknown assignment')
        return (name,)*len(self.order) if name in self.direct else self.choices[name]

    def dense(self, fields, dtype, columns, receipts, manifest):
        from .sealed_outputs import VerifiedOutputs
        return VerifiedOutputs(self, self.signature, self.index.canonical, fields, dtype,
                               columns, receipts, manifest)


def _freeze(panel, index):
    """Copy immutable decisions. Only call after verifying the plan and all upstream pins."""
    require(panel.order == index.keys, 'different clip order')
    direct, arms = tuple(panel.direct), tuple(panel.arms)
    targets = set(direct)
    require(bool(arms) and len(targets) == len(direct) and len(set(arms)) == len(arms)
            and {'X','A0','M0',arms[-1]} <= targets <= set(arms), 'direct system roster')
    require(set(panel.routes) == set(arms)-targets, 'route coverage')
    choices = {}
    for name in panel.routes:
        endpoints = tuple(panel.endpoints(name, panel.signature))
        require(len(endpoints) == len(index.keys) and set(endpoints) <= targets-{'X'}, 'invalid endpoint')
        choices[name] = endpoints
    seal = digest(['fresh-scores-v1', panel.signature, index.incoming, index.canonical, arms, direct, choices])
    return Cohort(index, arms, direct, MappingProxyType(choices), seal)


def from_observations(plan, keys, sources, features, parameters, *,
                      plan_sha, roster_sha, feature_sha, parameter_sha):
    """Production entry point. Compute the original decisions without labels or outcomes."""
    require(Path('/kaggle/working').is_dir(), 'private worker only')
    from .fresh_panel35 import Assignments35
    from .fresh_panel36 import Assignments36, PARENT
    versions = {PARENT: Assignments35,
                '7d76743b8ce8d0e7cc7bcd3177ad9e8c8d8e0ea6a39be10fd412e15621879a78': Assignments36}
    require(plan_sha in versions and digest(plan) == plan_sha, 'unverified panel')
    index = canonical_order(keys, sources, roster_sha)
    panel = versions[plan_sha](plan, keys, sources, features, parameters, plan_sha=plan_sha,
                               roster_sha=roster_sha, feature_sha=feature_sha, parameter_sha=parameter_sha)
    return _freeze(panel, index)


def layout(cohort, labels, attributes, reverb):
    """Bind the scorer's tag schema, including reverberation tags with no error entry."""
    idx = cohort.index
    expected, tags = schema(list(idx.keys), list(idx.sources), labels, attributes, reverb,
                            roster_sha=idx.canonical)
    return expected, digest([cohort.signature, tags])


def _bind(cohort, labels, attributes, reverb, columns, receipts, manifest):
    """Validate every direct system before exposing any lookup, including X once."""
    expected, signature = layout(cohort, labels, attributes, reverb)
    require(set(columns) == set(receipts) == set(cohort.direct), 'sparse column coverage')
    require(digest([signature, receipts]) == manifest, 'wrong attribute manifest')
    blocks = {}
    for name in cohort.direct:
        rows, marker = verify_rows(name, columns[name], expected, schema_sha=signature)
        require(receipts[name] == marker, 'attribute column drift')
        blocks[name] = rows
    support = {tag:tuple(i for i,key in enumerate(cohort.order) if tag in expected[key]) for tag in attributes}
    return MappingProxyType(blocks), MappingProxyType(support)


class FreshErrors(AttributePanel):
    """Use unchanged source bootstrap, omission, denominator and eligibility rules."""
    def __init__(self, cohort, labels, columns, *, receipts, manifest):
        require(Path('/kaggle/working').is_dir() and isinstance(cohort, Cohort), 'private cohort only')
        from scripts.v36.summarize_scores import GUARDS, REVERB
        self.blocks, self.support = _bind(cohort, labels, GUARDS, REVERB, columns, receipts, manifest)
        self.panel = cohort
        self.sources = cohort.index.sources

    def values(self, arm, tag):
        require(tag in self.support, 'unknown attribute')
        endpoints = self.panel.endpoints(arm, self.panel.signature)
        return [self.blocks[endpoints[i]][i][tag] for i in self.support[tag]]
