"""Synthetic IDs, labels, and column receipts only. Never call the score functions."""
from types import SimpleNamespace
from unittest import TestCase
from . import fresh_attributes as a


class TestFreshAttributes(TestCase):
    def setUp(self):
        # Incoming IDs and canonical IDs are deliberately different. Repeated
        # seven-row clusters are interleaved differently from either order.
        order = ['key'+str(i) for i in (8,2,14,1,5,11,3,13,6,7,10,9,4,12)]
        sources = ['b','a']*7
        self.keys, self.sources = order, sources
        self.incoming = a.roster_hash(order,sources)
        self.index = a.canonical_order(order,sources,self.incoming)
        self.direct = ('X','A0','M0','n100k5','h100k5','candidate')
        routed = ('defer','switch')
        self.routes = dict(defer=['A0','M0']*7, switch=['h100k5','n100k5']*7)
        self.stub = SimpleNamespace(arms=(*self.direct[:-1],*routed,'candidate'),
                                    direct=self.direct,order=self.index.keys,routes=self.routes,
                                    endpoints=lambda name, sig:self.routes[name],signature='original')
        self.panel = a._freeze(self.stub,self.index)
        self.tags = ['t'+str(i) for i in range(15)]
        self.labels = {k:['room'] for k in order}
        self.labels['key10'] = ['room','t1']
        self.labels['key2'] = ['t1','t3']
        self.columns = {name:{k:{t:float(i) for t in self.labels[k] if t!='room'}
                              for k in reversed(order)} for i,name in enumerate(self.direct)}
        self.expected,self.signature = a.layout(self.panel,self.labels,self.tags,{'room'})
        self.receipts = {k:a.verify_rows(k,v,self.expected,schema_sha=self.signature)[1]
                         for k,v in self.columns.items()}
        self.manifest = a.digest([self.signature,self.receipts])

    def attach(self, **changes):
        options = dict(cohort=self.panel,labels=self.labels,attributes=self.tags,reverb={'room'},
                       columns=self.columns,receipts=self.receipts,manifest=self.manifest)
        return a._bind(**dict(options,**changes))

    def test_source_follows_key_and_order_is_bound(self):
        by_id = dict(zip(self.keys,self.sources,strict=True))
        self.assertEqual(list(zip(self.index.keys,self.index.sources)),sorted(by_id.items()))
        self.assertNotEqual(self.index.incoming,self.index.canonical)
        self.assertNotEqual(self.index.sources,tuple(self.sources))
        swapped = self.sources[::-1]
        with self.assertRaisesRegex(ValueError,'membership'):
            a.canonical_order(self.keys,swapped,self.incoming)
        altered = a.canonical_order(self.keys,swapped,a.roster_hash(self.keys,swapped))
        with self.assertRaisesRegex(ValueError,'manifest'):
            self.attach(cohort=a._freeze(self.stub,altered))
        with self.assertRaisesRegex(ValueError,'source cluster'):
            a.canonical_order(self.keys,['a',*self.sources[1:]],self.incoming)

    def test_reordered_roster_preserves_membership_but_needs_new_receipt(self):
        keys,sources = self.keys[::-1],self.sources[::-1]
        new = a.canonical_order(keys,sources,a.roster_hash(keys,sources))
        self.assertEqual(self.index.canonical,new.canonical)
        self.assertNotEqual(self.index.incoming,new.incoming)
        with self.assertRaisesRegex(ValueError,'manifest'):
            self.attach(cohort=a._freeze(self.stub,new))

    def test_label_only_change_even_for_reverb(self):
        # Reverb-only clips have no entries. Bind even tags that produce no errors.
        labels = dict(self.labels)
        labels['key10'] = ['t1','room']
        self.attach(labels=labels)
        labels['key10'] = ['t1']
        with self.assertRaisesRegex(ValueError,'manifest'):
            self.attach(labels=labels)

    def test_complete_before_use_and_independent_manifest(self):
        for name in self.direct:
            with self.assertRaisesRegex(ValueError,'coverage'):
                self.attach(columns={k:v for k,v in self.columns.items() if k!=name})
        self.columns['X']['key10']['t1'] = 65.
        with self.assertRaisesRegex(ValueError,'drift'):
            self.attach()
        self.receipts['X'] = a.verify_rows('X',self.columns['X'],self.expected,schema_sha=self.signature)[1]
        with self.assertRaisesRegex(ValueError,'manifest'):
            self.attach()

    def test_recipient_copy_and_clip_membership(self):
        blocks,support = self.attach()
        self.assertEqual(tuple(self.panel.order[i] for i in support['t1']),('key10','key2'))
        self.assertEqual(support['t0'],())
        self.routes['switch'][0] = 'X'
        self.columns['A0']['key10']['t1'] = 99.
        self.assertEqual(self.panel.endpoints('switch',self.panel.signature)[0],'h100k5')
        self.assertEqual(blocks['A0'][support['t1'][0]]['t1'],1.)
        with self.assertRaisesRegex(ValueError,'invalid endpoint'):
            a._freeze(self.stub,self.index)
        with self.assertRaises(TypeError):
            blocks['A0'][support['t1'][0]]['t1'] = 6.
        with self.assertRaisesRegex(ValueError,'assignment'):
            self.panel.endpoints('switch',self.stub.signature)

    def test_wrong_policy_or_order(self):
        self.stub.signature = 'different'
        with self.assertRaisesRegex(ValueError,'manifest'):
            self.attach(cohort=a._freeze(self.stub,self.index))
        self.stub.order = self.stub.order[::-1]
        with self.assertRaisesRegex(ValueError,'clip order'):
            a._freeze(self.stub,self.index)

    def test_sparse_lookup_uses_canonical_offsets(self):
        # Look up opaque system IDs in the fixture, without running guard or statistics.
        blocks, support = self.attach()
        fixture = SimpleNamespace(panel=self.panel,blocks=blocks,support=support)
        lookup = a.FreshErrors.values
        # Numeric codes in the test are just positions in self.direct.
        # key10 is second in canonical order. key2 is seventh.
        self.assertEqual([self.direct[int(v)] for v in lookup(fixture,'switch','t1')],
                         ['n100k5','h100k5'])
        self.assertEqual([self.direct[int(v)] for v in lookup(fixture,'defer','t1')],['M0','A0'])
        self.assertEqual(lookup(fixture,'X','t1'),[0.,0.])
        self.assertEqual(lookup(fixture,'A0','t0'),[])
        with self.assertRaisesRegex(ValueError,'unknown attribute'):
            lookup(fixture,'X','room')
