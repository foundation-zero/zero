import { defineAsyncComponent } from "vue";
import { RouteRecordRaw } from "vue-router";

export const fiberOpticsRoutes: RouteRecordRaw = {
  path: "/fiber-optics",
  name: "fiberOptics",
  component: () => import("@/modules/fiber-optics/views/FiberOptics.vue"),
  meta: {
    layout: defineAsyncComponent(() => import("@/modules/fiber-optics/layouts/DefaultLayout.vue")),
    requiresAuth: false,
  },
};
