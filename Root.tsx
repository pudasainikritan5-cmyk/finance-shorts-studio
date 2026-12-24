import React from 'react';
import {Composition} from 'remotion';
import {FinanceShort} from './FinanceShort';
import {FinanceShortProps} from './types';

const defaultProps: FinanceShortProps = {
  title: 'Why your raise can still make you poorer',
  category: 'economics',
  channelName: 'Money, Explained',
  scenes: [
    {id: 'hook', type: 'hook', narration: 'Your boss gave you a raise. So why do you feel poorer?', emotion: 'curious', intensity: 0.7, pace: 'fast', durationInFrames: 150, headline: 'You got a raise…', subheadline: 'So why do you feel poorer?', sourceLabel: 'Hypothetical example'},
    {id: 'salary', type: 'comparison', narration: 'Imagine your salary rises three percent, from sixty thousand dollars to sixty-one thousand eight hundred.', emotion: 'clear', intensity: 0.45, pace: 'normal', durationInFrames: 210, headline: 'The raise', left: {label: 'BEFORE', value: '$60,000', detail: 'Starting salary'}, right: {label: 'AFTER +3%', value: '$61,800', detail: 'New salary'}, sourceLabel: 'Hypothetical example'},
    {id: 'prices', type: 'barChart', narration: 'But if prices rise five percent, a one-hundred-dollar basket now costs one hundred five dollars.', emotion: 'concerned', intensity: 0.55, pace: 'normal', durationInFrames: 210, headline: 'Prices moved faster', prefix: '$', items: [{label: 'Basket before', value: 100}, {label: 'Basket after +5%', value: 105}], sourceLabel: 'Hypothetical example'},
    {id: 'twist', type: 'bigNumber', narration: 'Your new salary buys what about fifty-eight thousand eight hundred fifty-seven old dollars bought. That is roughly one point nine percent less purchasing power.', emotion: 'reveal', intensity: 0.72, pace: 'slow', durationInFrames: 270, headline: 'Your raise bought less', value: 58857, prefix: '$', subheadline: 'About 1.9% less purchasing power', sourceLabel: 'Hypothetical example'},
    {id: 'question', type: 'question', narration: 'What rose faster for you this year: your income, or your bills?', emotion: 'warm', intensity: 0.55, pace: 'normal', durationInFrames: 150, question: 'What rose faster for you?', options: ['My income', 'My bills'], sourceLabel: 'Education, not financial advice'},
  ],
};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="FinanceShort"
    component={FinanceShort}
    durationInFrames={990}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={defaultProps}
    calculateMetadata={({props}) => ({
      durationInFrames: Math.max(30, props.scenes.reduce((sum, scene) => sum + scene.durationInFrames, 0)),
      props,
    })}
  />
);
