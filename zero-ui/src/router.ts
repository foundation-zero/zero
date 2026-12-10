import { createRouter, createWebHistory, RouteRecordRaw } from "vue-router";
import { INCLUDED_APPS, ZeroApps } from "./apps";
import { alarmRoutes } from "./modules/alarms/router";
import { grafanaRoute, sailSystemRoute, sharedRoutes } from "./modules/common/router";
import { conningRoutes } from "./modules/conning/router";
import { domesticRoutes } from "./modules/domestic/router";
import { fiberOpticsRoutes } from "./modules/fiber-optics/router";
import { loadsRoutes } from "./modules/loads/router";
import { powerRoutes } from "./modules/power-tags/router";
import { thrappRoutes } from "./modules/thrapp/router";
import { thrsimRoutes } from "./modules/thrsim/router";

const appRoutes: Record<ZeroApps, RouteRecordRaw> = {
  [ZeroApps.grafana]: grafanaRoute,
  [ZeroApps.sailSystem]: sailSystemRoute,
  [ZeroApps.thrsim]: thrsimRoutes,
  [ZeroApps.domestic]: domesticRoutes,
  [ZeroApps.loads]: loadsRoutes,
  [ZeroApps.thrs]: thrappRoutes,
  [ZeroApps.powerTags]: powerRoutes,
  [ZeroApps.alarms]: alarmRoutes,
  [ZeroApps.conning]: conningRoutes,
  [ZeroApps.fiberOptics]: fiberOpticsRoutes,
};

const includedRoutes = INCLUDED_APPS.map((app) => appRoutes[app]);

const router = createRouter({
  history: createWebHistory(),
  routes: [sharedRoutes, ...includedRoutes],
});

export default router;
