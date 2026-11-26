"""Deterministic scientific and integration checks; the suite needs no internet."""

import json
import re
import subprocess
import sys
import zipfile

from docx import Document
import numpy as np
import pandas as pd
import pytest
import requests
from scipy.special import ellipk

from sci_lab.__main__ import main
from sci_lab.analyzer import analyze
from sci_lab.equations import evaluate
from sci_lab.experiments_catalog import VARIANTS, detect_variants, get_experiment, identify
from sci_lab.human_noise import NoiseConfig, round_to_resolution, simulate
from sci_lab.matlab_exporter import export_matlab, matlab_string
from sci_lab.report_builder import build_reports
from sci_lab.researcher import research


@pytest.mark.parametrize('query,key', [('Simple Pendulum','simple_pendulum'),
    ('Compound Pendulum','compound_pendulum'), ("Kater’s reversible pendulum",'compound_pendulum'),
    ("Hooke's Law",'hookes_law'), ("Ohm's Law",'ohms_law'), ('Focal Length of a Convex Lens','convex_lens')])
def test_catalog_recognition(query, key):
    assert identify(query) == key
    assert detect_variants(query) == VARIANTS[key]


@pytest.mark.parametrize('key,variant', [(key,v) for key,vs in VARIANTS.items() for v in vs])
def test_ideal_models_recover_known_constant(key, variant):
    exp = get_experiment(key.replace('_',' '), variant)
    x,y = exp.transform(exp.x,exp.ideal())
    data = pd.DataFrame({'fit_x':x,'fit_y':y})
    result = analyze(exp,data)
    assert result.constant == pytest.approx(exp.accepted, abs=1e-10)
    assert result.constant_se < 1e-9


def test_large_angle_and_mass_physics():
    amplitude = get_experiment('Simple Pendulum','B')
    expected = 4*np.sqrt(.75/9.81)*ellipk(np.sin(amplitude.x*np.pi/360)**2)
    np.testing.assert_allclose(amplitude.ideal(), expected)
    assert np.all(np.diff(amplitude.ideal()) > 0)
    mass = get_experiment('Simple Pendulum','C')
    assert np.ptp(mass.ideal()) == 0
    data,_ = simulate(mass)
    assert analyze(mass,data).percent_error is None


def test_kater_conjugate_pivots():
    exp = get_experiment('Kater Pendulum','B')
    half = len(exp.x)//2
    np.testing.assert_allclose(exp.x[:half]*exp.x[half:][::-1], .08)
    np.testing.assert_allclose(exp.ideal()[:half],exp.ideal()[half:][::-1])


def test_noise_rounding_se_and_reproducibility():
    exp = get_experiment('Simple Pendulum')
    data,meta = simulate(exp, trials=3, seed=42)
    duplicate,duplicate_meta = simulate(exp,trials=3,seed=42)
    pd.testing.assert_frame_equal(data, duplicate)
    assert meta == duplicate_meta
    raw = data.filter(regex='^Trial ').to_numpy()
    np.testing.assert_allclose(raw/.01, np.round(raw/.01), atol=1e-10)
    np.testing.assert_allclose(data.x_measured/.001,np.round(data.x_measured/.001),atol=1e-10)
    np.testing.assert_allclose(data.Mean,raw.mean(axis=1)/20)
    np.testing.assert_allclose(data['Standard Error'],raw.std(axis=1,ddof=1)/np.sqrt(3)/20)
    assert np.any(raw[:,0] != raw[:,1])
    assert np.max(abs(raw - exp.ideal()[:,None]*20)) < 1.0
    assert meta['simulated'] is True
    assert not data.equals(simulate(exp,seed=43)[0])


@pytest.mark.parametrize('name', ['Simple Pendulum','Compound Pendulum'])
def test_gravity_noise_bounds_across_seeds(name):
    exp = get_experiment(name)
    errors = [analyze(exp,simulate(exp,seed=seed)[0]).percent_error for seed in range(100)]
    # No minimum error is imposed: a noisy experiment can accidentally be close.
    # No rejection sampling is used to force a preferred result.
    assert np.quantile(errors,.95) < 4
    assert max(errors) < 5
    assert np.std(errors) > .01


@pytest.mark.parametrize('trials',[0,1,-1,101])
def test_bad_trial_counts(trials):
    with pytest.raises(ValueError):
        simulate(get_experiment('Simple Pendulum'),trials=trials)


@pytest.mark.parametrize('equation',["__import__('os').system('echo bad')",'x.__class__','x[0]',
    '[a for a in x]','2**1000000','1/0','sqrt(-x)','exp(10000)','open(x)','x^2'])
def test_equations_reject_unsafe_or_invalid_inputs(equation):
    with pytest.raises(ValueError):
        evaluate(equation,x=np.array([1.,2.]))


def test_custom_chemistry_and_nonlinear_transform():
    beer = get_experiment('Beer-Lambert Law',equation='2.5*x+0.02',accepted=2.5)
    assert beer.key == 'custom'
    result = analyze(beer,simulate(beer)[0])
    assert result.constant == pytest.approx(2.5,rel=.02)
    kinetics = get_experiment('First-order kinetics',equation='exp(-0.3*x)',
                             x_min=0,x_max=5,fit_y='log(y)',accepted=-.3)
    result = analyze(kinetics,simulate(kinetics)[0])
    assert result.constant == pytest.approx(-.3,rel=.03)
    with pytest.raises(ValueError,match='Supply --equation'):
        get_experiment('Unknown topic')


def test_covariance_and_standard_errors():
    exp = get_experiment('Ohms Law','B')
    data,_ = simulate(exp)
    result = analyze(exp,data)
    x,y = data.fit_x.to_numpy(),data.fit_y.to_numpy()
    design = np.column_stack([x,np.ones(len(x))])
    beta = np.linalg.lstsq(design,y,rcond=None)[0]
    residual = y-design@beta
    covariance = np.linalg.inv(design.T@design)*(residual@residual)/(len(x)-2)
    np.testing.assert_allclose(result.covariance,covariance,rtol=1e-10)
    assert result.constant_se == pytest.approx(np.sqrt(covariance[0,0]))
    assert result.slope_ci95[0] < result.slope < result.slope_ci95[1]


class Response:
    def __init__(self,payload=None,text=''):
        self.payload,self.text = payload,text
    def raise_for_status(self):
        pass
    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, failure=None):
        self.failure,self.calls = failure,[]
    def get(self,url,**kwargs):
        self.calls.append((url,kwargs))
        if self.failure:
            raise self.failure
        if 'summary' in url:
            return Response({'extract':'<b>A pendulum oscillates.</b>'})
        if '/html' in url:
            return Response(text='<math alttext="T = 2 pi sqrt(L/g)"></math>')
        if 'crossref' in url:
            return Response({'message':{'items':[{'title':['<i>Pendulum teaching</i>'], 'DOI':'10.123/example',
                'author':[{'family':'Example'}], 'published':{'date-parts':[[2020]]}}]}})
        return Response({'results':[{'display_name':'Pendulum study', 'doi':'https://doi.org/10.456/example',
            'publication_year':2021,'authorships':[{'author':{'display_name':'Test Author'}}]}]})


def test_research_provider_success_and_source_equations(monkeypatch):
    monkeypatch.delenv('OPENALEX_API_KEY',raising=False)
    session = FakeSession()
    result = research(get_experiment('Simple Pendulum'),session=session)
    assert result['summary'] == 'A pendulum oscillates.'
    assert result['equations_from_source'] == ['T = 2 pi sqrt(L/g)']
    assert len(result['references']) == 4
    assert 'search_query=' in result['youtube_search']
    assert len(session.calls) == 4
    assert all(call[1]['timeout'] == (4.,4.) for call in session.calls)
    assert all('Authorization' not in c[1]['headers'] for c in session.calls)


@pytest.mark.parametrize('failure',[requests.Timeout(),requests.ConnectionError(),requests.HTTPError(),ValueError('bad JSON')])
def test_network_failures_fall_back(failure):
    session = FakeSession(failure)
    exp = get_experiment('Compound Pendulum')
    result = research(exp,session=session)
    assert result['theory'] == exp.theory
    assert len(result['references']) == 1
    assert len(session.calls) == 3
    assert all('fallback' in state for state in result['providers'].values())


def test_offline_never_requests_network():
    session = FakeSession(AssertionError('Network used in offline mode'))
    result = research(get_experiment('Compound Pendulum'),offline=True,session=session)
    assert result['theory'] and not session.calls


def test_malformed_schema_and_partial_success():
    class Malformed(FakeSession):
        def get(self,url,**kwargs):
            return Response({'message':None,'results':None}) if 'wikipedia' not in url else super().get(url,**kwargs)
    result = research(get_experiment('Simple Pendulum'),session=Malformed())
    assert result['summary']
    assert 'fallback' in result['providers']['crossref']
    assert 'fallback' in result['providers']['openalex']


def test_reports_and_matlab_export(tmp_path):
    exp = get_experiment('Compound Pendulum')
    data,metadata = simulate(exp)
    result = analyze(exp,data)
    sources = research(exp,offline=True)
    md,docx,graph = build_reports(exp,data,result,sources,metadata,tmp_path)
    script = export_matlab(exp,data,result,tmp_path/'analysis_compound_pendulum.m',metadata)
    text = script.read_text()
    for token in ['polyfit(x, y, 1)','raw_trials = [','constant_fn = @(p) 4*pi^2/p(1)',
                  'parameter_se','covariance','percent_error','errorbar(',"'-r300'",'SIMULATED DATA']:
        assert token in text
    assert 'numpy' not in text and 'import ' not in text
    assert text.count('[') == text.count(']')
    assert text.count('(') == text.count(')')
    for name, column in [('x','fit_x'),('y','fit_y'),('y_se','fit_y_se')]:
        match = re.search(r'^'+name+r' = \[([^\]]+)\];',text,re.M)
        exported = np.array([float(value) for value in match.group(1).split(';')])
        np.testing.assert_array_equal(exported, data[column].to_numpy())
    assert matlab_string("Kater's\nlab") == "'Kater''s lab'"
    headings = ['Aim','Objectives','Apparatus','Theoretical Background','Experiment Variants',
                'Methodology','Raw & Processed Data Tables','Embedded Graph','Error Analysis','Conclusion','Formatted References']
    assert all('## '+heading in md.read_text() for heading in headings)
    document = Document(docx)
    assert len(document.inline_shapes) == 1
    assert len(document.tables) == 3
    assert 'SIMULATED DATA' in '\n'.join(p.text for p in document.paragraphs)
    with zipfile.ZipFile(docx) as archive:
        assert any(name.startswith('word/media/') for name in archive.namelist())
    assert graph.stat().st_size > 10000


@pytest.mark.parametrize('prefix',[[],['generate']])
def test_cli_both_forms(tmp_path,prefix):
    completed = subprocess.run([sys.executable,'-m','sci_lab',*prefix,'Compound Pendulum',
                               '--offline','--out',str(tmp_path)],capture_output=True,text=True)
    assert completed.returncode == 0,completed.stderr
    out = tmp_path/'compound_pendulum_a_seed42'
    assert {p.suffix for p in out.iterdir()} >= {'.csv','.json','.md','.docx','.png','.m'}
    assert json.loads((out/'metadata.json').read_text())['simulated']
    assert json.loads((out/'analysis.json').read_text())['constant'] == pytest.approx(9.81,rel=.04)


def test_cli_list_and_errors(tmp_path,capsys):
    assert main(['Simple Pendulum','--list-variants']) == 0
    assert 'Mass independence' in capsys.readouterr().out
    for args in [['Simple Pendulum','--trials','1'],['Simple Pendulum','--variant','Z'],
                 ['Custom','--equation','x','--x-min','2','--x-max','1'],
                 ['Simple Pendulum','--y-resolution','0'],['Simple Pendulum','--seed','-1']]:
        with pytest.raises(SystemExit) as error:
            main([*args,'--offline','--out',str(tmp_path)])
        assert error.value.code == 2


def test_no_overwrite(tmp_path):
    args = ['Hookes Law','--offline','--out',str(tmp_path)]
    main(args)
    original = (tmp_path/'hooke_s_law_a_seed42'/'data.csv').read_bytes()
    with pytest.raises(SystemExit):
        main(args)
    assert (tmp_path/'hooke_s_law_a_seed42'/'data.csv').read_bytes() == original
