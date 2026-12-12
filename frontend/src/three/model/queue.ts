import type { EventRow } from '../../api/types';
import { cueForEvent, type Cue, type CueContext } from './cues';

export interface ActiveCue {
  id: number;
  cue: Cue;
}

/** Plays the cues of new events one at a time, oldest first. */
export class CueQueue {
  private started = false;
  private seen = 0;
  private waiting: Cue[] = [];
  private lastId = 0;

  /**
   * Adds the cues of the events newer than the ones already seen.
   * The first call only marks what is there, so opening the dashboard does not replay old activity.
   */
  push(events: readonly EventRow[], ctx: CueContext): void {
    const fresh = events.filter((event) => event.id > this.seen).sort((a, b) => a.id - b.id);
    if (!this.started) {
      this.started = true;
      this.seen = fresh.reduce((newest, event) => Math.max(newest, event.id), 0);
      return;
    }
    for (const event of fresh) {
      this.seen = event.id;
      const cue = cueForEvent(event, ctx);
      if (cue) {
        this.waiting.push(cue);
      }
    }
  }

  /** Forgets the cues that have not been played. */
  drop(): void {
    this.waiting = [];
  }

  /** Takes the next cue, or null when none is waiting. */
  pop(): ActiveCue | null {
    const cue = this.waiting.shift();
    if (!cue) {
      return null;
    }
    this.lastId += 1;
    return { id: this.lastId, cue };
  }
}
