import { defineAsyncComponent } from "vue";
import { RouteRecordRaw } from "vue-router";

export const thrsimRoutes: RouteRecordRaw = {
  path: "/thrsim",
  redirect: () => ({ name: "thrsim/simulation" }),
  meta: {
    layout: defineAsyncComponent(() => import("@/modules/thrsim/layouts/DefaultLayout.vue")),
    requiresAuth: false,
  },
  children: [
    {
      path: "simulation",
      name: "thrsim/simulation",
      component: () => import("@/modules/thrsim/views/Simulation.vue"),
    },
  ],
};
