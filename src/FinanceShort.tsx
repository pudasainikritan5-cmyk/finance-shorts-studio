import React from 'react';
import {AbsoluteFill, Audio, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {FinanceShortProps} from './types';
import {Background, Captions, Header, ProgressBar} from './components/ui';
import {SceneRenderer} from './scenes/Scenes';

export const FinanceShort: React.FC<FinanceShortProps> = (props) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  let start = 0;
  const starts = props.scenes.map((scene) => {
    const current = start;
    start += scene.durationInFrames;
    return current;
  });

  return (
    <AbsoluteFill>
      <Background category={props.category} />
      {props.scenes.map((scene, index) => {
        const sceneStart = starts[index];
        const local = frame - sceneStart;
        const fadeIn = interpolate(local, [0, 8], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        const fadeOut = interpolate(local, [scene.durationInFrames - 8, scene.durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        // v2 transition punch: quick scale settle + light flash on scene entry.
        const punch = interpolate(local, [0, 7, 14], [1.045, 1.012, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        // v3 constant camera: slow push-in + alternating pan every scene,
        // so the frame never sits still (retention).
        const prog = Math.min(1, Math.max(0, local / Math.max(1, scene.durationInFrames)));
        const dir = index % 2 === 0 ? 1 : -1;
        const camScale = punch * (1 + 0.06 * prog);
        const camX = dir * (-16 + 32 * prog);
        const camY = -8 + 16 * prog + Math.sin(local / 26) * 3;
        const flash = index === 0 ? 0 : interpolate(local, [0, 6], [0.14, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        return (
          <Sequence key={scene.id} from={sceneStart} durationInFrames={scene.durationInFrames}>
            <AbsoluteFill style={{opacity: Math.min(fadeIn, fadeOut), transform: `translate(${camX}px, ${camY}px) scale(${camScale})`}}>
              <SceneRenderer scene={scene} category={props.category} />
              <Captions text={scene.narration} durationInFrames={scene.durationInFrames} category={props.category} />
            </AbsoluteFill>
            {flash > 0 ? <AbsoluteFill style={{background: 'white', opacity: flash, pointerEvents: 'none'}} /> : null}
          </Sequence>
        );
      })}
      <Header category={props.category} channelName={props.channelName} />
      <ProgressBar progress={durationInFrames ? frame / durationInFrames : 0} category={props.category} />
      {props.audioFile ? <Audio src={staticFile(props.audioFile)} /> : null}
      {props.musicFile ? <Audio src={staticFile(props.musicFile)} volume={props.musicVolume ?? 0.08} loop /> : null}
    </AbsoluteFill>
  );
};
