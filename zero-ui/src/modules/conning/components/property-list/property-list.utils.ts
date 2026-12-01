import { createContext } from "reka-ui";
import type { Ref } from "vue";
import type { PropertyListVariant } from "./property-list.types";

type PropertyListContext = { variant: Ref<PropertyListVariant> };

/** A list tells its lines and labels its variant, so the variant is set once, on the list. */
export const [injectPropertyListContext, providePropertyListContext] =
  createContext<PropertyListContext>("PropertyList");
