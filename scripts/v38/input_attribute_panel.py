"""Use a single input error column as both reference denominator and registered comparator."""
from pathlib import Path
from types import MappingProxyType

from .attribute_panel import AttributePanel,schema,verify_rows
from .panel_join import JoinedPanel,require


def verify_input_role(arms,direct,recipients,columns,manifest):
    require(len(arms)==len(set(arms)) and len(direct)==len(set(direct)),'duplicate input role')
    require('X' in direct and 'X' in arms and arms[-1]!='X','missing direct input or selected input')
    require('X' not in recipients and 'X' not in recipients.values(),'routing through input')
    require(set(direct)|set(recipients)==set(arms) and not set(direct)&set(recipients),'role coverage')
    require(set(columns)==set(manifest)==set(direct),'input column must appear exactly once')


class InputAttributePanel(AttributePanel):
    """Preserve the older class and reuse its sparse lookups and recording-level inference."""
    def __init__(self,panel,sources,labels,columns,*,manifest,decision_sha,schema_sha):
        require(Path('/kaggle/working').is_dir() and isinstance(panel,JoinedPanel),'private joined panel only')
        from scripts.v36.summarize_scores import GUARDS,REVERB
        require(decision_sha==panel.decision_sha,'changed decisions')
        recipients={name:target for name,(_,target) in panel.routes.items()}
        verify_input_role(panel.arms,panel.direct,recipients,columns,manifest)
        expected,sig=schema(list(panel.keys),sources,labels,GUARDS,REVERB,roster_sha=panel.roster_sha)
        require(sig==schema_sha,'score labels')
        blocks={}
        for name in panel.direct:
            block,marker=verify_rows(name,columns[name],expected,schema_sha=sig)
            require(manifest[name]==marker,'changed error payload')
            blocks[name]=block
        self.panel=panel
        self.sources=tuple(sources)
        self.blocks=MappingProxyType(blocks)
        self.support=MappingProxyType({tag:tuple(i for i,k in enumerate(panel.keys) if tag in expected[k])
                                       for tag in GUARDS})
