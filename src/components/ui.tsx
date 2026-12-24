import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {CATEGORY_PRESETS, Category} from '../types';

export const FONT = 'Inter, Arial, Helvetica, sans-serif';

// Deterministic floating money glyphs so no frame ever feels empty (v2).
const GLYPHS = [
  {ch: '$', x: 90, y: 300, size: 120, speed: 0.9, phase: 0},
  {ch: '%', x: 880, y: 420, size: 96, speed: 0.7, phase: 2},
  {ch: '$', x: 820, y: 1180, size: 150, speed: 0.55, phase: 4},
  {ch: '+', x: 140, y: 1020, size: 90, speed: 1.1, phase: 1},
  {ch: '%', x: 180, y: 1500, size: 80, speed: 0.8, phase: 3},
  {ch: '$', x: 920, y: 1560, size: 88, speed: 1.0, phase: 5},
  {ch: '=', x: 500, y: 210, size: 72, speed: 0.65, phase: 2.5},
  {ch: '+', x: 700, y: 820, size: 64, speed: 1.2, phase: 0.5},
];

export const Background: React.FC<{category: Category}> = ({category}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const preset = CATEGORY_PRESETS[category];
  const drift = interpolate(frame, [0, 1800], [0, 120], {extrapolateRight: 'clamp'});
  // Slow push-in across the whole video keeps the frame alive.
  const zoom = interpolate(frame, [0, Math.max(1, durationInFrames)], [1, 1.07], {extrapolateRight: 'clamp'});
  const pulse = 1 + 0.03 * Math.sin(frame / 28);
  return (
    <AbsoluteFill style={{background: `radial-gradient(circle at 20% 10%, ${preset.accent}33, transparent 42%), radial-gradient(circle at 90% 85%, ${preset.accent2}26, transparent 45%), linear-gradient(160deg, ${preset.bg}, #020617 72%)`, overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: -200, transform: `translateY(${drift}px) scale(${zoom})`, backgroundImage: 'linear-gradient(rgba(255,255,255,.045) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.045) 1px, transparent 1px)', backgroundSize: '72px 72px'}} />
      <div style={{position: 'absolute', width: 760, height: 760, borderRadius: '50%', border: `2px solid ${preset.accent}22`, right: -330, top: 180, transform: `scale(${pulse})`}} />
      <div style={{position: 'absolute', width: 520, height: 520, borderRadius: '50%', border: `2px solid ${preset.accent2}1f`, left: -260, bottom: 160, transform: `scale(${2 - pulse})`}} />
      {GLYPHS.map((g, i) => (
        <div key={i} style={{
          position: 'absolute', left: g.x, top: g.y + Math.sin(frame / 40 * g.speed + g.phase) * 26,
          fontFamily: FONT, fontSize: g.size, fontWeight: 1000, lineHeight: 1,
          color: i % 2 ? preset.accent2 : preset.accent, opacity: 0.09,
          transform: `rotate(${Math.sin(frame / 55 * g.speed + g.phase) * 9}deg)`,
        }}>{g.ch}</div>
      ))}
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

// v2 captions: max 4 words, big/bold uppercase, active-word pop, hard
// no-clip guarantees, parked above YouTube's bottom UI safe zone (~210px).
const WORDS_PER_CAPTION = 4;

export const Captions: React.FC<{text: string; durationInFrames: number; category: Category}> = ({text, durationInFrames, category}) => {
  const frame = useCurrentFrame();
  const words = text.split(/\s+/).filter(Boolean);
  const active = Math.min(words.length - 1, Math.floor((frame / Math.max(1, durationInFrames)) * words.length));
  const start = Math.floor(active / WORDS_PER_CAPTION) * WORDS_PER_CAPTION;
  const visible = words.slice(start, start + WORDS_PER_CAPTION);
  const preset = CATEGORY_PRESETS[category];
  // Shrink for long words/phrases so text can never reach the screen edge.
  const chars = visible.join(' ').length;
  const longest = Math.max(0, ...visible.map((w) => w.length));
  const fontSize = chars > 30 || longest > 13 ? 44 : chars > 24 || longest > 11 ? 50 : 58;
  return (
    <div style={{position: 'absolute', left: 40, right: 40, bottom: 215, minHeight: 170, display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 6}}>
      <div style={{
        maxWidth: '100%', boxSizing: 'border-box', overflowWrap: 'anywhere', wordBreak: 'break-word',
        background: 'rgba(2,6,23,.82)', border: '1px solid rgba(255,255,255,.18)', borderRadius: 28,
        padding: '26px 34px', textAlign: 'center', fontFamily: FONT, fontSize, lineHeight: 1.16,
        fontWeight: 950, color: 'white', textTransform: 'uppercase', letterSpacing: 0.5,
        boxShadow: '0 24px 70px rgba(0,0,0,.4)',
        textShadow: '0 3px 0 rgba(0,0,0,.9), 3px 0 0 rgba(0,0,0,.55), -3px 0 0 rgba(0,0,0,.55), 0 10px 28px rgba(0,0,0,.65)',
      }}>
        {visible.map((word, i) => {
          const index = start + i;
          const isActive = index === active;
          return (
            <span key={`${word}-${index}`} style={{
              color: isActive ? preset.accent2 : 'white',
              transform: isActive ? 'scale(1.1)' : undefined,
              // Extra margin around the scaled active word so it never
              // visually collides with its neighbours.
              display: 'inline-block',
              marginLeft: isActive && i > 0 ? 14 : 0,
              marginRight: i === visible.length - 1 ? 0 : isActive ? 34 : 20,
              maxWidth: '100%', overflowWrap: 'anywhere',
            }}>{word}</span>
          );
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

export const Headline: React.FC<{headline?: string; subheadline?: string; sourceLabel?: string}> = ({headline, subheadline, sourceLabel}) => {
  const frame = useCurrentFrame();
  // v3 mid-scene beat: underline sweeps in ~1.8s in, then gently pulses.
  const sweep = interpolate(frame, [52, 82], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const glow = 0.55 + 0.25 * Math.sin(frame / 18);
  return (
  <div style={{fontFamily: FONT, textAlign: 'center', padding: '0 58px'}}>
    {headline ? <Rise><div style={{color: 'white', fontSize: 72, lineHeight: 1.04, fontWeight: 950, letterSpacing: -1.5}}>{headline}</div>
      <div style={{height: 8, borderRadius: 99, margin: '20px auto 0', width: `${62 * sweep}%`, background: 'rgba(255,255,255,.85)', opacity: glow}} /></Rise> : null}
    {subheadline ? <Rise delay={7}><div style={{color: 'rgba(255,255,255,.76)', fontSize: 37, lineHeight: 1.25, fontWeight: 650, marginTop: 24}}>{subheadline}</div></Rise> : null}
    {sourceLabel ? <div style={{color: 'rgba(255,255,255,.52)', fontSize: 25, fontWeight: 650, marginTop: 20}}>{sourceLabel}</div> : null}
  </div>
  );
};

export const formatNumber = (value: number, decimals = 0) =>
  value.toLocaleString('en-US', {minimumFractionDigits: decimals, maximumFractionDigits: decimals});

export const Counter: React.FC<{value: number; prefix?: string; suffix?: string; decimals?: number; color: string; fontSize?: number}> = ({value, prefix = '', suffix = '', decimals = 0, color, fontSize = 150}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame, fps, config: {damping: 22, stiffness: 70}});
  const current = value * s;
  // v3: after counting, keep breathing (scale + glow pulse) — never static.
  const breathe = 1 + 0.018 * Math.sin(frame / 16);
  const glowPx = 40 + 22 * (0.5 + 0.5 * Math.sin(frame / 16));
  return <div style={{fontFamily: FONT, color, fontSize, fontWeight: 1000, letterSpacing: -4, lineHeight: 1, textAlign: 'center', transform: `scale(${breathe})`, textShadow: `0 0 ${glowPx}px ${color}77`}}>{prefix}{formatNumber(current, decimals)}{suffix}</div>;
};

export const Card: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div style={{background: 'rgba(255,255,255,.075)', border: '1px solid rgba(255,255,255,.16)', borderRadius: 36, padding: 38, boxShadow: '0 30px 90px rgba(0,0,0,.32)', backdropFilter: 'blur(10px)', ...style}}>{children}</div>
);
