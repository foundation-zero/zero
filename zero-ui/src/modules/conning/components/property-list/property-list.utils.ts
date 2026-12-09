import { createContext } from "reka-ui";
import type { Ref } from "vue";
import type { PropertyListSize, PropertyListVariant } from "./property-list.types";

type PropertyListContext = { variant: Ref<PropertyListVariant>; size: Ref<PropertyListSize> };

/** A list tells its parts its variant and size, so both are set once, on the list. */
export const [injectPropertyListContext, providePropertyListContext] =
  createContext<PropertyListContext>("PropertyList");
