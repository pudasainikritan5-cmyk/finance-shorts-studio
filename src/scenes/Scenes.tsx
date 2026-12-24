import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {CATEGORY_PRESETS, Category, Scene} from '../types';
import {Card, Counter, FONT, Headline, Rise, formatNumber} from '../components/ui';

const Shell: React.FC<{scene: Scene; children: React.ReactNode}> = ({scene, children}) => (
  <div style={{position: 'absolute', inset: 0, paddingTop: 205, paddingBottom: 410, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 44}}>
    <Headline headline={scene.headline} subheadline={scene.subheadline} sourceLabel={scene.sourceLabel} />
    <div style={{padding: '0 58px'}}>{children}</div>
  </div>
);

// v2 hook: giant animated number/keyword in a progress ring over rising
// bars, so the first frame is dense and scroll-stopping (no emoji: tofu).
const hookHero = (scene: Scene): string => {
  const text = `${scene.headline ?? ''} ${scene.subheadline ?? ''} ${scene.narration}`;
  const num = text.match(/\$?\d[\d,.]*\s?(%|k|K|M|B|x)?/);
  if (num && /\d/.test(num[0])) return num[0].trim();
  const words = (scene.headline ?? scene.narration).replace(/[^A-Za-z ]/g, '').split(/\s+/).filter((w) => w.length > 3);
  return (words.sort((a, b) => b.length - a.length)[0] ?? 'MONEY').toUpperCase();
};

const HookScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = CATEGORY_PRESETS[category];
  const hero = hookHero(scene);
  const heroSize = hero.length > 9 ? 110 : hero.length > 6 ? 150 : 200;
  const pop = spring({frame: frame - 4, fps, config: {damping: 13, stiffness: 150, mass: 0.9}});
  const ring = interpolate(frame, [0, Math.max(30, scene.durationInFrames)], [0, 1], {extrapolateRight: 'clamp'});
  const R = 300;
  const circumference = 2 * Math.PI * R;
  const bars = [0.35, 0.55, 0.45, 0.75, 0.65, 1];
  return (
    <Shell scene={scene}>
      <div style={{position: 'relative', height: 700, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <div style={{position: 'absolute', bottom: 30, left: 30, right: 30, height: 340, display: 'flex', alignItems: 'flex-end', gap: 26}}>
          {bars.map((h, i) => {
            const s = spring({frame: frame - 6 - i * 5, fps, config: {damping: 17, stiffness: 110}});
            return <div key={i} style={{flex: 1, height: `${h * 100 * s}%`, borderRadius: '22px 22px 8px 8px', background: `linear-gradient(180deg, ${i === bars.length - 1 ? p.accent2 : p.accent}, transparent)`, opacity: 0.5}} />;
          })}
        </div>
        <svg width={660} height={660} viewBox="0 0 660 660" style={{position: 'absolute'}}>
          <circle cx={330} cy={330} r={R} fill="rgba(2,6,23,.55)" stroke="rgba(255,255,255,.14)" strokeWidth={16} />
          <circle cx={330} cy={330} r={R} fill="none" stroke={p.accent2} strokeWidth={16} strokeLinecap="round"
            strokeDasharray={circumference} strokeDashoffset={circumference * (1 - ring)}
            transform="rotate(-90 330 330)" />
        </svg>
        <div style={{position: 'relative', textAlign: 'center', fontFamily: FONT, transform: `scale(${interpolate(pop, [0, 1], [0.6, 1])})`, opacity: pop, padding: '0 40px'}}>
          <div style={{color: p.accent2, fontSize: heroSize, fontWeight: 1000, lineHeight: 1, letterSpacing: -3, textShadow: `0 0 60px ${p.accent2}66`}}>{hero}</div>
          <div style={{display: 'inline-block', marginTop: 34, color: '#020617', background: p.accent2, borderRadius: 999, padding: '16px 34px', fontSize: 40, fontWeight: 1000, letterSpacing: 3}}>WAIT FOR THE TWIST</div>
        </div>
      </div>
    </Shell>
  );
};

const BigNumberScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const p = CATEGORY_PRESETS[category];
  return <Shell scene={scene}><Card><Counter value={scene.value ?? 0} prefix={scene.prefix} suffix={scene.suffix} decimals={scene.decimals} color={p.accent2} /></Card></Shell>;
};

const BarChartScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig(); const p = CATEGORY_PRESETS[category];
  const items = scene.items ?? []; const max = Math.max(1, ...items.map((i) => Math.abs(i.value)));
  return <Shell scene={scene}><Card>{items.map((item, i) => {
    const s = spring({frame: frame - i * 7, fps, config: {damping: 18, stiffness: 110}});
    return <div key={item.label} style={{marginBottom: i === items.length - 1 ? 0 : 34, fontFamily: FONT}}>
      <div style={{display: 'flex', justifyContent: 'space-between', color: 'white', fontSize: 34, fontWeight: 800, marginBottom: 12}}><span>{item.label}</span><span style={{color: item.color ?? p.accent2}}>{scene.prefix ?? ''}{formatNumber(item.value * s, scene.decimals ?? 0)}{scene.suffix ?? ''}</span></div>
      <div style={{height: 42, borderRadius: 999, background: 'rgba(255,255,255,.12)', overflow: 'hidden'}}><div style={{height: '100%', width: `${(Math.abs(item.value) / max) * 100 * s}%`, borderRadius: 999, background: `linear-gradient(90deg, ${item.color ?? p.accent}, ${p.accent2})`}} /></div>
    </div>;
  })}</Card></Shell>;
};

const LineChartScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const frame = useCurrentFrame(); const p = CATEGORY_PRESETS[category];
  const points = scene.points ?? []; const max = Math.max(1, ...points.map((x) => x.value)); const min = Math.min(0, ...points.map((x) => x.value));
  const W = 820, H = 430;
  const coords = points.map((point, i) => [points.length === 1 ? W / 2 : (i / (points.length - 1)) * W, H - ((point.value - min) / Math.max(1, max - min)) * (H - 70) - 35] as const);
  const path = coords.map((c, i) => `${i === 0 ? 'M' : 'L'} ${c[0]} ${c[1]}`).join(' ');
  const progress = interpolate(frame, [8, 72], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <Shell scene={scene}><Card>
    <svg width="100%" viewBox={`0 0 ${W} ${H}`} style={{overflow: 'visible'}}>
      {[0.25, 0.5, 0.75].map((r) => <line key={r} x1="0" x2={W} y1={H * r} y2={H * r} stroke="rgba(255,255,255,.13)" strokeWidth="2" />)}
      <path d={path} fill="none" stroke={p.accent} strokeWidth="13" strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - progress} />
      {coords.map((c, i) => <g key={i} opacity={progress >= (points.length === 1 ? 0 : i / (points.length - 1)) ? 1 : 0}><circle cx={c[0]} cy={c[1]} r="17" fill={p.accent2} stroke="#020617" strokeWidth="6" /></g>)}
    </svg>
    <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: FONT, color: 'rgba(255,255,255,.78)', fontSize: 29, fontWeight: 750}}>{points.map((point) => <span key={point.label}>{point.label}<br /><span style={{color: p.accent2}}>{scene.prefix ?? ''}{formatNumber(point.value)}{scene.suffix ?? ''}</span></span>)}</div>
  </Card></Shell>;
};

const ComparisonScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const p = CATEGORY_PRESETS[category];
  const Side = ({side, color, delay}: {side?: Scene['left']; color: string; delay: number}) => (
    <Rise delay={delay} style={{flex: 1}}><Card style={{height: 470, textAlign: 'center', fontFamily: FONT, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
      <div style={{color: 'rgba(255,255,255,.72)', fontSize: 32, fontWeight: 850, letterSpacing: 1}}>{side?.label}</div>
      <div style={{color, fontSize: 76, fontWeight: 1000, lineHeight: 1.05, margin: '28px 0'}}>{side?.value}</div>
      <div style={{color: 'white', fontSize: 33, lineHeight: 1.3, fontWeight: 650}}>{side?.detail}</div>
    </Card></Rise>
  );
  return <Shell scene={scene}><div style={{display: 'flex', gap: 28, alignItems: 'stretch'}}><Side side={scene.left} color={p.accent} delay={4} /><div style={{alignSelf: 'center', fontFamily: FONT, color: '#020617', background: p.accent2, width: 82, height: 82, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 34, fontWeight: 1000}}>VS</div><Side side={scene.right} color={p.accent2} delay={12} /></div></Shell>;
};

const TimelineScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const p = CATEGORY_PRESETS[category];
  return <Shell scene={scene}><div style={{position: 'relative', paddingLeft: 54}}>
    <div style={{position: 'absolute', left: 18, top: 10, bottom: 10, width: 6, borderRadius: 99, background: `linear-gradient(${p.accent}, ${p.accent2})`}} />
    {(scene.events ?? []).map((event, i) => <Rise key={`${event.year}-${event.label}`} delay={i * 10}><div style={{position: 'relative', marginBottom: 38, fontFamily: FONT}}>
      <div style={{position: 'absolute', left: -52, top: 8, width: 34, height: 34, borderRadius: '50%', background: p.accent2, border: '7px solid #020617'}} />
      <div style={{color: p.accent2, fontSize: 38, fontWeight: 1000}}>{event.year}</div>
      <div style={{color: 'white', fontSize: 42, fontWeight: 900, lineHeight: 1.15}}>{event.label}</div>
      {event.detail ? <div style={{color: 'rgba(255,255,255,.72)', fontSize: 31, lineHeight: 1.3, marginTop: 6}}>{event.detail}</div> : null}
    </div></Rise>)}
  </div></Shell>;
};

const MoneyFlowScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig(); const p = CATEGORY_PRESETS[category];
  const flows = scene.flows ?? []; const total = Math.max(1, flows.reduce((a, b) => a + Math.abs(b.value), 0));
  return <Shell scene={scene}><Card>
    <div style={{display: 'flex', height: 92, borderRadius: 28, overflow: 'hidden', marginBottom: 38}}>{flows.map((flow, i) => {
      const s = spring({frame: frame - i * 6, fps, config: {damping: 20, stiffness: 100}});
      return <div key={flow.label} style={{width: `${(Math.abs(flow.value) / total) * 100 * s}%`, background: flow.color ?? [p.accent, p.accent2, '#f472b6', '#94a3b8', '#34d399'][i % 5]}} />;
    })}</div>
    {flows.map((flow, i) => <Rise key={flow.label} delay={i * 6}><div style={{display: 'flex', justifyContent: 'space-between', fontFamily: FONT, color: 'white', fontSize: 36, fontWeight: 800, padding: '15px 0', borderTop: i ? '1px solid rgba(255,255,255,.12)' : undefined}}><span>{flow.label}</span><span style={{color: flow.color ?? p.accent2}}>{scene.prefix ?? '$'}{formatNumber(flow.value, scene.decimals ?? 0)}{scene.suffix ?? ''}</span></div></Rise>)}
  </Card></Shell>;
};

const ListScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const p = CATEGORY_PRESETS[category];
  return <Shell scene={scene}><div>{(scene.steps ?? []).map((step, i) => <Rise key={step} delay={i * 9}><Card style={{display: 'flex', gap: 26, alignItems: 'center', marginBottom: 26, padding: 32}}>
    <div style={{flex: '0 0 auto', width: 76, height: 76, borderRadius: 24, background: i % 2 ? p.accent2 : p.accent, color: '#020617', fontFamily: FONT, fontSize: 40, fontWeight: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{i + 1}</div>
    <div style={{fontFamily: FONT, color: 'white', fontSize: 42, lineHeight: 1.2, fontWeight: 850}}>{step}</div>
  </Card></Rise>)}</div></Shell>;
};

const CalculatorScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const p = CATEGORY_PRESETS[category];
  const row = (label: string, value: string, color = 'white') => <div style={{display: 'flex', justifyContent: 'space-between', gap: 30, fontFamily: FONT, fontSize: 38, fontWeight: 800, padding: '22px 0', borderBottom: '1px solid rgba(255,255,255,.13)'}}><span style={{color: 'rgba(255,255,255,.72)'}}>{label}</span><span style={{color, textAlign: 'right'}}>{value}</span></div>;
  return <Shell scene={scene}><Card>
    {row(scene.principalLabel ?? 'You put in', `${scene.prefix ?? '$'}${formatNumber(scene.principal ?? 0)}`)}
    {row('Assumed return', scene.rateLabel ?? 'Hypothetical')}
    {row('Time', `${scene.years ?? 0} years`)}
    <div style={{fontFamily: FONT, textAlign: 'center', color: 'rgba(255,255,255,.72)', fontSize: 32, fontWeight: 850, letterSpacing: 2, marginTop: 34}}>COULD GROW TO</div>
    <Counter value={scene.result ?? 0} prefix={scene.prefix ?? '$'} color={p.accent2} fontSize={118} />
  </Card></Shell>;
};

const QuoteScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const p = CATEGORY_PRESETS[category];
  return <Shell scene={scene}><Rise><Card style={{textAlign: 'center', padding: '58px 46px'}}>
    <div style={{fontFamily: FONT, color: p.accent2, fontSize: 110, lineHeight: 0.6}}>“</div>
    <div style={{fontFamily: FONT, color: 'white', fontSize: 56, lineHeight: 1.22, fontWeight: 900}}>{scene.quote}</div>
    {scene.attribution ? <div style={{fontFamily: FONT, color: 'rgba(255,255,255,.68)', fontSize: 32, fontWeight: 750, marginTop: 34}}>— {scene.attribution}</div> : null}
  </Card></Rise></Shell>;
};

const QuestionScene: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  const p = CATEGORY_PRESETS[category];
  return <Shell scene={{...scene, headline: scene.headline ?? scene.question}}><div style={{display: 'flex', flexDirection: 'column', gap: 26}}>{(scene.options ?? []).map((option, i) => <Rise key={option} delay={8 + i * 9}><div style={{fontFamily: FONT, textAlign: 'center', color: i % 2 ? '#020617' : 'white', background: i % 2 ? p.accent2 : 'rgba(255,255,255,.1)', border: `2px solid ${p.accent}`, borderRadius: 999, padding: '28px 34px', fontSize: 42, fontWeight: 950}}>{option}</div></Rise>)}
    <Rise delay={30}><div style={{fontFamily: FONT, textAlign: 'center', color: p.accent2, fontSize: 40, fontWeight: 1000, letterSpacing: 2, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18}}>COMMENT YOUR ANSWER<span style={{display: 'inline-block', width: 0, height: 0, borderLeft: '20px solid transparent', borderRight: '20px solid transparent', borderTop: `30px solid ${p.accent2}`}} /></div></Rise>
  </div></Shell>;
};

export const SceneRenderer: React.FC<{scene: Scene; category: Category}> = ({scene, category}) => {
  switch (scene.type) {
    case 'hook': return <HookScene scene={scene} category={category} />;
    case 'bigNumber': return <BigNumberScene scene={scene} category={category} />;
    case 'barChart': return <BarChartScene scene={scene} category={category} />;
    case 'lineChart': return <LineChartScene scene={scene} category={category} />;
    case 'comparison': return <ComparisonScene scene={scene} category={category} />;
    case 'timeline': return <TimelineScene scene={scene} category={category} />;
    case 'moneyFlow': return <MoneyFlowScene scene={scene} category={category} />;
    case 'list': return <ListScene scene={scene} category={category} />;
    case 'calculator': return <CalculatorScene scene={scene} category={category} />;
    case 'quote': return <QuoteScene scene={scene} category={category} />;
    case 'question': return <QuestionScene scene={scene} category={category} />;
    default: return <HookScene scene={scene} category={category} />;
  }
};
