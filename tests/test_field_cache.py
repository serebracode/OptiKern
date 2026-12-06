import unittest
import numpy as np
import optikern.directional_field as df


class CacheTests(unittest.TestCase):
    def setUp(self):df.clear_field_cache()
    def tearDown(self):df.clear_field_cache()

    def test_translation_canvas_and_internal_shapes_match_uncached(self):
        for directional in (True,False):
            cfg=df.Config(sigmas=(2.,4.),directional=directional)
            normals=df._normals(cfg)
            for offset in (0,7):
                mask=np.zeros((90,120+offset),bool)
                mask[25:55,20+offset:40+offset]=True
                mask[32:45,25+offset:35+offset]=False
                mask[15:18,28+offset:31+offset]=True
                actual=df._field(mask,cfg,normals)
                expected=df._uncached_field(mask,cfg,normals)
                for a,b in zip(actual,expected):np.testing.assert_allclose(a,b,atol=1e-12,rtol=1e-10)
            self.assertEqual(len(df._FIELD_CACHE),1 if directional else 2)

    def test_eviction_respects_buffer_budget(self):
        cfg=df.Config(sigmas=(2.,));normal=df._normals(cfg)
        a=np.zeros((50,60),bool);a[12:35,15:40]=True
        df._field(a,cfg,normal)
        previous_limit=df._FIELD_CACHE_LIMIT
        try:
            df._FIELD_CACHE_LIMIT=df._FIELD_CACHE_BYTES
            a[20:25,20:25]=False
            df._field(a,cfg,normal)
            self.assertEqual(len(df._FIELD_CACHE),1)
            self.assertLessEqual(df._FIELD_CACHE_BYTES,df._FIELD_CACHE_LIMIT)
        finally:
            df._FIELD_CACHE_LIMIT=previous_limit

    def test_internal_ink_and_settings_invalidate_and_memory_bound(self):
        cfg=df.Config(sigmas=(2.,));normal=df._normals(cfg)
        a=np.zeros((50,60),bool);a[12:35,15:40]=True
        df._field(a,cfg,normal)
        a[20:25,20:25]=False
        df._field(a,cfg,normal)
        self.assertEqual(len(df._FIELD_CACHE),2)
        self.assertLessEqual(df._FIELD_CACHE_BYTES,df._FIELD_CACHE_LIMIT)
        df.clear_field_cache();self.assertEqual(df._FIELD_CACHE_BYTES,0)
