import * as React from "react";

const MOBILE_BREAKPOINT = 1200;

export function useIsMobile() {
  const mediaQuery = `(max-width: ${MOBILE_BREAKPOINT - 1}px)`;
  const subscribe = React.useCallback((onChange: () => void) => {
    const query = window.matchMedia(mediaQuery);
    query.addEventListener("change", onChange);
    return () => query.removeEventListener("change", onChange);
  }, [mediaQuery]);
  const getSnapshot = React.useCallback(
    () => window.matchMedia(mediaQuery).matches,
    [mediaQuery],
  );
  return React.useSyncExternalStore(subscribe, getSnapshot, () => false);
}

// New hook for viewport height detection
export function useViewportHeight() {
  const [height, setHeight] = React.useState<number>(0);

  React.useEffect(() => {
    const updateHeight = () => {
      // Use visual viewport API if available (modern browsers)
      if (window.visualViewport) {
        setHeight(window.visualViewport.height);
      } else {
        // Fallback to window.innerHeight
        setHeight(window.innerHeight);
      }
    };

    updateHeight();

    if (window.visualViewport) {
      window.visualViewport.addEventListener("resize", updateHeight);
      return () =>
        window.visualViewport?.removeEventListener("resize", updateHeight);
    } else {
      window.addEventListener("resize", updateHeight);
      return () => window.removeEventListener("resize", updateHeight);
    }
  }, []);

  return height;
}
