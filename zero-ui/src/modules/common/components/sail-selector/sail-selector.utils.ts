import { createContext } from "reka-ui";
import type { SailSelectorContext } from "./sail-selector.types";

export const [injectSailSelectorContext, provideSailSelectorContext] =
  createContext<SailSelectorContext>("SailSelector");
