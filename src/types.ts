export type Category =
  | 'business'
  | 'personal-finance'
  | 'investing'
  | 'economics'
  | 'psychology'
  | 'history';

export type SceneType =
  | 'hook'
  | 'bigNumber'
  | 'barChart'
  | 'lineChart'
  | 'comparison'
  | 'timeline'
  | 'moneyFlow'
  | 'list'
  | 'calculator'
  | 'quote'
  | 'question';

export type ChartItem = {label: string; value: number; color?: string};
export type TimelineEvent = {year: string; label: string; detail?: string};
export type CompareSide = {label: string; value: string; detail?: string};

export type Scene = {
  id: string;
  type: SceneType;
  narration: string;
  emotion?: string;
  intensity?: number;
  pace?: 'slow' | 'normal' | 'fast';
  durationInFrames: number;
  headline?: string;
  subheadline?: string;
  sourceLabel?: string;
  value?: number;
  prefix?: string;
  suffix?: string;
  decimals?: number;
  items?: ChartItem[];
  points?: ChartItem[];
  left?: CompareSide;
  right?: CompareSide;
  events?: TimelineEvent[];
  flows?: ChartItem[];
  steps?: string[];
  principalLabel?: string;
  principal?: number;
  rateLabel?: string;
  years?: number;
  result?: number;
  quote?: string;
  attribution?: string;
  question?: string;
  options?: string[];
};

export type FinanceShortProps = {
  title: string;
  category: Category;
  channelName?: string;
  audioFile?: string;
  musicFile?: string;
  musicVolume?: number;
  scenes: Scene[];
};

export const CATEGORY_PRESETS: Record<
  Category,
  {label: string; accent: string; accent2: string; bg: string}
> = {
  business: {label: 'BUSINESS', accent: '#38bdf8', accent2: '#facc15', bg: '#07111f'},
  'personal-finance': {label: 'PERSONAL FINANCE', accent: '#34d399', accent2: '#fbbf24', bg: '#061711'},
  investing: {label: 'INVESTING EDUCATION', accent: '#a78bfa', accent2: '#34d399', bg: '#120a24'},
  economics: {label: 'ECONOMICS', accent: '#fb923c', accent2: '#38bdf8', bg: '#1c1005'},
  psychology: {label: 'MONEY PSYCHOLOGY', accent: '#f472b6', accent2: '#facc15', bg: '#1d0714'},
  history: {label: 'MONEY HISTORY', accent: '#f59e0b', accent2: '#e7c873', bg: '#191106'},
};
