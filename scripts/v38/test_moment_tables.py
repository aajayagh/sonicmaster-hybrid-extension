"""Test future R34 table wiring with invented outcomes and already committed history."""
import copy
import csv
import io
from unittest import TestCase
from unittest.mock import patch

from . import make_tables as paper, moment_tables as mt
from .test_followup_tables import fixture
from .verify_paper import panel_package


def setup_panel(zero=0, upper=-1e-9, threshold=1e-9, absolute=True):
    cfg, data, q = fixture('r34')
    arm = mt.CANDIDATE
    ok = absolute and threshold > 0
    q.update(valid_draws=10000, undefined=0, conservative_lower=threshold, estimate=.001,
             conditional_ci95=[threshold,.003], leave_source_out=dict.fromkeys(map(str,range(80)),.001))
    data.update(sources=80, clips=560, seed=42, coverage=dict.fromkeys(mt.NEW,560),
                decision=dict(status='review_required', proposed=arm if ok else None,
                              eligible=[arm] if ok else []))
    data['gates'][arm]['passed'] = absolute
    guard = dict(guard=.03, eligible=True, n=96, sources=63, violated=False, ci95=[-.02,.07])
    data['guards'] = {arm:{'clip':guard}}
    names = (mt.FIXED, *mt.NEW)
    arms = {k:dict(zero_truth=zero, zero_base=0, clipped=0,
                   means=dict.fromkeys(mt.METRICS,0.)) for k in names}
    pairs = {k:{m:dict(estimate=0.,valid_draws=10000,omissions=80,ci95=[-.02,.02],
                       omit_min=-.001,omit_max=.001) for m in mt.METRICS} for k in names[:-1]}
    arms[mt.FIXED]['means'].update(clean=.01,base=.005)
    pairs[mt.FIXED]['clean'].update(estimate=-.01,ci95=[-.03,upper])
    pairs[mt.FIXED]['base'].update(estimate=-.005,ci95=[-.01,-.003])
    data['diagnostics'] = dict(arms=arms,lapped_minus=pairs)
    return cfg, data, dict(cpu_worker_wall_seconds=100.)


class MomentTables(TestCase):
    def test_separate_raw_and_pseudovalue_fad(self):
        f = dict(method='paired delete-group jackknife t', groups=20, valid_draws=10000,
                 estimate=-.2, paired_percentile_ci95=[-.29,-.16],
                 jackknife_estimate=-.1, ci95=[-.12,-.08])
        self.assertEqual(mt.fad_fallback(f), dict(MomentFADGroups=20, MomentFADJack='-0.100000',
                                                 MomentFADJackCI='[-0.120000, -0.080000]'))
        for key, bad in [('groups',19), ('method','BCa'), ('valid_draws',9999),
                         ('jackknife_estimate',f['estimate']), ('ci95',f['paired_percentile_ci95'])]:
            with self.subTest(key=key), self.assertRaises((AssertionError, ValueError)):
                mt.fad_fallback(dict(f,**{key:bad}))

    def test_method_dimensions_require_exact_support(self):
        with patch.dict(paper.SOURCES,clear=True):
            cfg = paper.committed('r34','protocol')
            self.assertEqual(mt.method_dimensions(cfg),dict(
                MomentBlock=512, MomentBlocks=2580, MomentPairs=256,
                MomentWindow=2048, MomentHop=512, MomentPad=1024))
            for key, token in [('diagnostics','2048'), ('synthesis','2580'),
                               ('synthesis','256 disjoint'), ('diagnostics','hop 512')]:
                with self.subTest(key=key,token=token), self.assertRaises((AssertionError, ValueError)):
                    mt.method_dimensions(dict(cfg,**{key:cfg[key].replace(token,'0')}))

    def test_descriptive_and_decision_conditions_are_independent(self):
        for zero,high,lower,absolute,clean,eligible in [
                (0,-1e-9,0.,True,1,0),(0,0.,1e-9,True,0,1),
                (1,-.001,1e-9,True,0,1),(0,-.001,1e-9,False,1,0)]:
            values, files = mt.describe(*setup_panel(zero,high,lower,absolute))
            self.assertEqual((values['MomentLowerClean'],values['MomentEligible']),(clean,eligible))
            self.assertEqual((values['MomentControls'],values['MomentHistory']),(207,205))
            self.assertEqual([len(files['r34_'+s+'.tex'].splitlines()) for s in
                              ('absolute','matched','effects','moments')],[8,3,7,3])
            policies = list(csv.DictReader(io.StringIO(files['r34_policies.csv'])))
            self.assertEqual(len(policies),208)
            self.assertEqual([r['system'] for r in policies if r['role']=='candidate'],['lapped34'])
            diag = list(csv.DictReader(io.StringIO(files['r34_diagnostics.csv'])))
            self.assertEqual(len(diag),12)
            self.assertEqual({(r['comparator'],r['metric']) for r in diag},
                             {(c,m) for c in ('free29','energy34','direct34') for m in mt.METRICS})
            self.assertIn('[-0.200000, 0.300000]',files['r34_effects.tex'])

    def test_bad_diagnostic_or_substitution(self):
        for key in ('source','direction','drop','role','support','proposal','coverage','zero','missing'):
            cfg,data,rec = setup_panel()
            diag = data['diagnostics']
            delta = diag['lapped_minus']['free29']['clean']
            if key=='source':
                delta['omissions']=79
            elif key=='direction':
                delta['estimate']=.01
            elif key=='drop':
                del diag['lapped_minus']['direct34']['base']
            elif key=='role':
                cfg['alternatives']=['energy34']
            elif key=='support':
                delta['valid_draws']=9999
            elif key=='proposal':
                data['decision']['proposed']='direct34'
            elif key=='coverage':
                data['coverage']['energy34']=559
            elif key=='zero':
                diag['arms']['energy34']['zero_base']=1
            else:
                delta['ci95']=None
            with self.subTest(key=key),self.assertRaises((AssertionError,ValueError)):
                mt.describe(cfg,data,rec)

    def test_history_and_binding(self):
        with patch.dict(paper.SOURCES,clear=True):
            ledger = paper.SOURCES
            cfg = paper.committed('r34','protocol')
            _,data,rec = setup_panel()
            fixed = paper.committed('r34','render_preflight')
            old = {k:paper.committed('r32',k) for k in ('protocol','result','receipts')}
            prior = {k:ledger['r32',k][2] for k in old}
            prior['review'] = mt.review_hash('r32')
            stage = old['receipts']['stage']
            render = {k:'a'*64 for k in cfg['groups']}
            src = dict(prior=prior, r32=dict(manifest=stage['manifest']), render=render)
            jobs = []
            for plan in cfg['compute']['jobs']:
                role = plan['role']
                proof = dict(protocol=ledger['r34','protocol'][2], revision=ledger['r34','protocol'][1],
                             gpu=False, role=role, clips=560, arms=cfg['groups'].get(role),
                             payload={'spectral.json':'fixture'})
                source = {k:proof[k] for k in ('revision','protocol','role')}
                if role=='summary':
                    source.update(src)
                    proof.update(payload='p',weights=cfg['weights'])
                else:
                    source.update(network=cfg['inputs']['fitboth'])
                    proof.update(sources=80, network_sha=source['network'])
                proof.update(elapsed=25.,build=mt.lock_hash(source))
                jobs.append(dict(proof=proof, source=source, remote=dict(ref=plan['ref'], private=True,
                                 sha256=fixed['worker_sha'].get(role), version=1, gpu=False, internet=False)))
            rec.update(gpu_seconds=0, jobs=jobs, prior=prior, stage=stage,
                       prior_stage=old['receipts']['prior_stage'], network=cfg['inputs']['fitboth'])
            data['technical']=dict(prior=prior,render=render,manifest=stage['manifest'],
                                   weights=cfg['weights'],network=rec['network'],
                                   fixed_exports=cfg['inputs']['fixed_exports'])
            ledger['r34','result']=('','','p')
            ledger['r34','receipts']=('','','q')
            changes = dict(candidate=mt.CANDIDATE, result='p', receipts='q',
                           spectral_sha256=dict.fromkeys(cfg['groups'],'fixture'))
            def load(tag,stem):
                if (tag,stem)==('r34','render_preflight'):
                    return fixed
                self.assertEqual(tag,'r32')
                return old[stem]
            mt.history(cfg,data,rec,changes,load,ledger)
            for fault in ('internet','render','review','store','spectral','network','version',
                          'build','sha','duration','clip_count','fit'):
                broken = copy.deepcopy(rec)
                if fault=='internet':
                    broken['jobs'][0]['remote']['internet']=True
                elif fault=='render':
                    broken['jobs'][-1]['source']['render']['direct']='b'*64
                elif fault=='review':
                    broken['prior']['review']='old'
                elif fault=='store':
                    broken['stage']['collaborators']=1
                elif fault=='spectral':
                    broken['jobs'][0]['proof']['payload']['spectral.json']='new'
                elif fault=='network':
                    broken['network']='unregistered'
                elif fault=='build':
                    broken['jobs'][1]['source']['extra']='foreign'
                elif fault=='sha':
                    broken['jobs'][2]['remote']['sha256']='0'*64
                elif fault=='duration':
                    broken['jobs'][2]['proof']['elapsed']+=1.
                elif fault=='clip_count':
                    broken['jobs'][1]['proof']['clips']=559
                elif fault=='fit':
                    broken['jobs'][0]['proof']['network_sha']='0'*64
                else:
                    broken['jobs'][1]['remote']['version']=2
                with self.subTest(fault=fault),self.assertRaises(ValueError):
                    mt.history(cfg,data,broken,changes,load,ledger)

    def test_no_open_panel_in_earlier_draft(self):
        self.assertNotIn('r34',paper.FOLLOWUPS['r32'])
        self.assertEqual(paper.FOLLOWUPS['r34'],(*paper.FOLLOWUPS['r32'],'r34'))
        with patch.object(mt,'review_hash',side_effect=ValueError('review missing')), \
             patch.object(mt,'trace') as trace:
            with self.assertRaisesRegex(ValueError,'review missing'):
                mt.append({},None,None)
            trace.assert_not_called()

    def test_zip_contract(self):
        names = ['r34_policies.csv','r34_diagnostics.csv']
        fragments = [r'\datarows{r34_'+stem+'}' for stem in ('absolute','matched','effects','moments')]
        panel_package(''.join(fragments),names,'r34','moments')
        panel_package('',[],'r34','moments')
        for parts,files in ((fragments[1:],names),(fragments*2,names),(fragments,names[1:]),
                            (fragments,names*2),([],names)):
            with self.assertRaises(ValueError):
                panel_package(''.join(parts),files,'r34','moments')
