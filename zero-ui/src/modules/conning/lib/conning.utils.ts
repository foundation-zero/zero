import { createContext } from "reka-ui";
import { useId } from "vue";

type RegionContext = { titleId: string };

const [injectRegionContext, provideRegionContext] = createContext<RegionContext>("ConningRegion");

/**
 * Makes a panel, section or card a region named by the title inside it: the region provides the
 * id that its title takes, so the nearest region names a title.
 */
export function provideRegion() {
  const titleId = useId();
  provideRegionContext({ titleId });
  return titleId;
}

/** The id the title of the nearest panel, section or card takes. */
export const injectRegionTitleId = () => injectRegionContext().titleId;
