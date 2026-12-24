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
        return (
          <Sequence key={scene.id} from={sceneStart} durationInFrames={scene.durationInFrames}>
            <AbsoluteFill style={{opacity: Math.min(fadeIn, fadeOut)}}>
              <SceneRenderer scene={scene} category={props.category} />
              <Captions text={scene.narration} durationInFrames={scene.durationInFrames} category={props.category} />
            </AbsoluteFill>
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
