import type { CapacitorConfig } from "@capacitor/cli";

// The Android app is the same screens in a frame. `npx cap sync android` copies them in.
const config: CapacitorConfig = {
  appId: "com.kaixisblock.cupea", // never changes: Android would see another app
  appName: "Cupea",
  webDir: "dist",
  backgroundColor: "#1B4DDB",
  plugins: {
    SystemBars: { style: "DARK", initialViewportFitValueHint: "cover" }, // white icons over the blue
  },
};

export default config;
