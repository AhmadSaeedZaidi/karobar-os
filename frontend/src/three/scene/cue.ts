import type { Cue } from '../model/cues';

/** A cue with a number that changes each time a new cue is raised. */
export interface ActiveCue {
  id: number;
  cue: Cue;
}
