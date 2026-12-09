import { createContext } from "reka-ui";
import type { Ref } from "vue";
import type { ConningCardSize } from "./conning-card.types";

type ConningCardContext = { size: Ref<ConningCardSize> };

/** A card tells its title its size, so the size is set once, on the card. */
export const [injectConningCardContext, provideConningCardContext] =
  createContext<ConningCardContext>("ConningCard");
