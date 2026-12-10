# Product: Heat system

> **Draft v1.** What is shared by every app in Zero UI (where it runs, the users, the principles)
> is in the root [PRODUCT.md](../../../../PRODUCT.md); this file adds what is specific to the Heat system.

## What it is

The Heat system (`thrapp`, route `/thrs`; formerly THRS) shows, controls and explains S/Y Zero's thermal
system. Each module has a mimic, its modes, its control and its monitoring: domestic hot water,
PVT, PCM, adsorption, thrusters, drives and shore power, DC converters. The Heat simulator
(`thrsim`) runs the same modules in simulation.

## Who uses it, for what

1. **Engineers on board**: see whether each module is healthy and whether it runs automatic or
   manual; trace a fault across the mimic; change a setpoint safely and see that the plant took
   it; take manual control and hand it back.
2. **The owners' team**: want the yacht energy-efficient without losing comfort.
3. **IT**: see that the thermal system's controllers and sensors are communicating.

## Principles

These come after the shared principles in the root [PRODUCT.md](../../../../PRODUCT.md).

1. **Users see "Heat system", never "THRS".** The simulator is the "Heat simulator".
2. **Measure everything.** Data is knowledge. All sensors and actuators report data, so that the
   performance of the system can be analyzed.
3. **No concessions on comfort.** This is a high-end superyacht with no concessions on comfort.

## Energy efficiency

1. **Optimized performance.** The performance of the boat should be tuned for the best possible
   energy efficiency.
2. **Energy insights.** Visualizations clarify energy performance.
