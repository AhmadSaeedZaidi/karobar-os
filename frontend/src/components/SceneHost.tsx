import { Component, Suspense, useState, type ReactNode } from 'react';

function hasWebGL(): boolean {
  try {
    const canvas = document.createElement('canvas');
    return (canvas.getContext('webgl2') ?? canvas.getContext('webgl')) !== null;
  } catch {
    return false;
  }
}

class SceneBoundary extends Component<{ children: ReactNode; fallback: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

/**
 * Loads a scene only in a browser that can draw it.
 * Without WebGL, or if the scene throws, the fallback stands in and the rest of the page works.
 */
export function SceneHost({ children, fallback = null }: { children: ReactNode; fallback?: ReactNode }) {
  const [supported] = useState(hasWebGL);
  if (!supported) {
    return <>{fallback}</>;
  }
  return (
    <SceneBoundary fallback={fallback}>
      <Suspense fallback={fallback}>{children}</Suspense>
    </SceneBoundary>
  );
}
