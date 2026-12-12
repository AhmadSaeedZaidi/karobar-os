import { Damped, dampStep } from './motion';

/**
 * Keeps one set of eased values per item id. An item keeps its current values when the list
 * around it changes, so a crate or a parcel moves from where it is instead of jumping.
 */
export class Tweens {
  private readonly states = new Map<string, Damped[]>();

  /**
   * Aligns the store with the current items.
   * @param targets the goal values of each item.
   * @param start the values a new item starts from. An item without a start value begins at its target.
   * @param snap true to put every item on its target at once.
   */
  sync(
    ids: readonly string[],
    targets: readonly (readonly number[])[],
    start: readonly (readonly number[] | undefined)[] | null,
    snap: boolean,
  ): void {
    const live = new Set(ids);
    for (const id of this.states.keys()) {
      if (!live.has(id)) {
        this.states.delete(id);
      }
    }
    ids.forEach((id, index) => {
      const target = targets[index];
      const existing = this.states.get(id);
      if (existing && existing.length === target.length) {
        existing.forEach((channel, channelIndex) => {
          channel.target = target[channelIndex];
          if (snap) {
            channel.value = target[channelIndex];
          }
        });
        return;
      }
      const from = start?.[index] ?? target;
      this.states.set(
        id,
        target.map((value, channelIndex) => ({ value: snap ? value : from[channelIndex], target: value })),
      );
    });
  }

  /** Returns the current values of an item, or undefined when the item is not in the store. */
  read(id: string): number[] | undefined {
    const channels = this.states.get(id);
    return channels?.map((channel) => channel.value);
  }

  /** Eases every item toward its target. Returns true while any item is still moving. */
  step(dt: number, lambda: number): boolean {
    let moving = false;
    for (const channels of this.states.values()) {
      for (const channel of channels) {
        if (dampStep(channel, lambda, dt)) {
          moving = true;
        }
      }
    }
    return moving;
  }
}
