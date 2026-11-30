import { defineAsyncComponent } from "vue";
import { RouteRecordRaw } from "vue-router";

export const conningRoutes: RouteRecordRaw = {
  path: "/conning",
  name: "conning",
  component: () => import("@/modules/conning/views/Conning.vue"),
  meta: {
    layout: defineAsyncComponent(() => import("@/modules/conning/layouts/DefaultLayout.vue")),
    requiresAuth: false,
  },
};
