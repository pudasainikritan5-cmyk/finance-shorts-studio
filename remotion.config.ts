import {Config} from '@remotion/cli/config';

// v2 encoding quality: first real render came out ~1.49 Mbps and soft.
// CRF 17 + high JPEG frame quality keeps gradients/text crisp for YouTube.
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
Config.setCodec('h264');
Config.setCrf(17);
Config.setPixelFormat('yuv420p');
Config.setAudioBitrate('192k');
Config.setOverwriteOutput(true);
Config.setConcurrency(2);
