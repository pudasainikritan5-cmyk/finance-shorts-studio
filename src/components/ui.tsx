import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {CATEGORY_PRESETS, Category} from '../types';

export const FONT = 'Inter, Arial, Helvetica, sans-serif';

export const Background: React.FC<{category: Category}> = ({category}) => {
  const frame = useCurrentFrame();
  const preset = CATEGORY_PRESETS[category];
  const drift = interpolate(frame, [0, 1800], [0, 120], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: `radial-gradient(circle at 20% 10%, ${preset.accent}33, transparent 42%), radial-gradient(circle at 90% 85%, ${preset.accent2}26, transparent 45%), linear-gradient(160deg, ${preset.bg}, #020617 72%)`, overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: -200, transform: `translateY(${drift}px)`, backgroundImage: 'linear-gradient(rgba(255,255,255,.045) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.045) 1px, transparent 1px)', backgroundSize: '72px 72px'}} />
      <div style={{position: 'absolute', width: 760, height: 760, borderRadius: '50%', border: `2px solid ${preset.accent}22`, right: -330, top: 180}} />
      <div style={{position: 'absolute', width: 520, height: 520, borderRadius: '50%', border: `2px solid ${preset.accent2}1f`, left: -260, bottom: 160}} />
    </AbsoluteFill>
  );
};

export const Header: React.FC<{category: Category; channelName?: string}> = ({category, channelName}) => {
  const preset = CATEGORY_PRESETS[category];
  return (
    <div style={{position: 'absolute', top: 54, left: 56, right: 56, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: FONT, zIndex: 5}}>
      <div style={{color: '#020617', background: preset.accent, borderRadius: 999, padding: '12px 22px', fontSize: 27, fontWeight: 900, letterSpacing: 2}}>{preset.label}</div>
      {channelName ? <div style={{color: 'rgba(255,255,255,.72)', fontSize: 28, fontWeight: 700}}>{channelName}</div> : null}
    </div>
  );
};

export const ProgressBar: React.FC<{progress: number; category: Category}> = ({progress, category}) => (
  <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 12, background: 'rgba(255,255,255,.14)', zIndex: 8}}>
    <div style={{height: '100%', width: `${Math.min(100, Math.max(0, progress * 100))}%`, background: CATEGORY_PRESETS[category].accent2}} />
  </div>
);

export const Captions: React.FC<{text: string; durationInFrames: number; category: Category}> = ({text, durationInFrames, category}) => {
  const frame = useCurrentFrame();
  const words = text.split(/\s+/).filter(Boolean);
  const active = Math.min(words.length - 1, Math.floor((frame / Math.max(1, durationInFrames)) * words.length));
  const start = Math.max(0, Math.min(active - 2, Math.max(0, words.length - 7)));
  const visible = words.slice(start, start + 7);
  const preset = CATEGORY_PRESETS[category];
  return (
    <div style={{position: 'absolute', left: 48, right: 48, bottom: 118, minHeight: 150, display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 6}}>
      <div style={{background: 'rgba(2,6,23,.78)', border: '1px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '24px 30px', textAlign: 'center', fontFamily: FONT, fontSize: 48, lineHeight: 1.18, fontWeight: 850, color: 'white', boxShadow: '0 24px 70px rgba(0,0,0,.35)'}}>
        {visible.map((word, i) => {
          const index = start + i;
          return <span key={`${word}-${index}`} style={{color: index === active ? preset.accent2 : 'white', transform: index === active ? 'scale(1.06)' : undefined, display: 'inline-block', marginRight: 12}}>{word}</span>;
        })}
      </div>
    </div>
  );
};

export const Rise: React.FC<{delay?: number; children: React.ReactNode; style?: React.CSSProperties}> = ({delay = 0, children, style}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: frame - delay, fps, config: {damping: 16, stiffness: 130, mass: 0.8}});
  return <div style={{opacity: s, transform: `translateY(${interpolate(s, [0, 1], [54, 0])}px) scale(${interpolate(s, [0, 1], [0.96, 1])})`, ...style}}>{children}</div>;
};

export const Headline: React.FC<{headline?: string; subheadline?: string; sourceLabel?: string}> = ({headline, subheadline, sourceLabel}) => (
  <div style={{fontFamily: FONT, textAlign: 'center', padding: '0 58px'}}>
    {headline ? <Rise><div style={{color: 'white', fontSize: 72, lineHeight: 1.04, fontWeight: 950, letterSpacing: -1.5}}>{headline}</div></Rise> : null}
    {subheadline ? <Rise delay={7}><div style={{color: 'rgba(255,255,255,.76)', fontSize: 37, lineHeight: 1.25, fontWeight: 650, marginTop: 24}}>{subheadline}</div></Rise> : null}
    {sourceLabel ? <div style={{color: 'rgba(255,255,255,.52)', fontSize: 25, fontWeight: 650, marginTop: 20}}>{sourceLabel}</div> : null}
  </div>
);

export const formatNumber = (value: number, decimals = 0) =>
  value.toLocaleString('en-US', {minimumFractionDigits: decimals, maximumFractionDigits: decimals});

export const Counter: React.FC<{value: number; prefix?: string; suffix?: string; decimals?: number; color: string; fontSize?: number}> = ({value, prefix = '', suffix = '', decimals = 0, color, fontSize = 150}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame, fps, config: {damping: 22, stiffness: 70}});
  const current = value * s;
  return <div style={{fontFamily: FONT, color, fontSize, fontWeight: 1000, letterSpacing: -4, lineHeight: 1, textAlign: 'center', textShadow: `0 0 46px ${color}55`}}>{prefix}{formatNumber(current, decimals)}{suffix}</div>;
};

export const Card: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div style={{background: 'rgba(255,255,255,.075)', border: '1px solid rgba(255,255,255,.16)', borderRadius: 36, padding: 38, boxShadow: '0 30px 90px rgba(0,0,0,.32)', backdropFilter: 'blur(10px)', ...style}}>{children}</div>
);
