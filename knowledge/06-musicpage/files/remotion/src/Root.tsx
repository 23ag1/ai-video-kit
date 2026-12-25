import { Composition } from "remotion";
import { Demo, calcMeta } from "./Demo";
import { HandV2 } from "./HandV2";
import { BratLyrics, bratDefaults } from "./BratLyrics";
import demo from "./demo.json";
import type { Recipe } from "./types";

// `Demo` = the full edit; render any other recipe (e.g. a one-technique gallery clip) with --props=<recipe.json>.
export const RemotionRoot: React.FC = () => <><Composition id="Demo" component={Demo} calculateMetadata={calcMeta} width={1080} height={1920} fps={60} durationInFrames={832} defaultProps={demo as unknown as Recipe} /><Composition id="HandV2" component={HandV2} width={1080} height={1920} fps={60} durationInFrames={832} /><Composition id="Brat" component={BratLyrics} width={1080} height={1920} fps={30} durationInFrames={416} defaultProps={bratDefaults} /></>;
