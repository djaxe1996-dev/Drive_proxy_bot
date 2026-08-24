import { useState } from "react";

import {
  AnimatePresence,
  motion,
} from "framer-motion";

import Header from "./components/Header";
import BottomNavigation from "./components/BottomNavigation";

import HomePage from "./pages/HomePage";
import SubscriptionPage from "./pages/SubscriptionPage";
import SupportPage from "./pages/SupportPage";
import InfoPage from "./pages/InfoPage";
import ProfilePage from "./pages/ProfilePage";

export default function App() {
  const [
    activeTab,
    setActiveTab,
  ] = useState("home");

  const renderPage = () => {
    switch (activeTab) {
      case "subscription":
        return (
          <SubscriptionPage />
        );

      case "support":
        return (
          <SupportPage />
        );

      case "info":
        return (
          <InfoPage />
        );

      case "profile":
        return (
          <ProfilePage />
        );

      case "home":
      default:
        return (
          <HomePage
            onNavigate={setActiveTab}
          />
        );
    }
  };

  return (
    <div
      className="
        min-h-screen
        overflow-x-hidden
        bg-[#08090f]
        text-white
      "
    >
      <div
        className="app-background"
        aria-hidden="true"
      >
        <div className="aurora aurora-violet" />
        <div className="aurora aurora-cyan" />
        <div className="aurora aurora-emerald" />
        <div className="network-grid" />
        <div className="data-route data-route-one" />
        <div className="data-route data-route-two" />
        <div className="data-route data-route-three" />
        <div className="network-pulse network-pulse-one" />
        <div className="network-pulse network-pulse-two" />
        <div className="network-pulse network-pulse-three" />
      </div>

      <Header
        activeTab={activeTab}
        onNavigate={setActiveTab}
      />

      <main
        className="
          relative
          z-10
          mx-auto
          w-full
          max-w-[440px]
          px-4
          pb-[105px]
          pt-4
        "
      >
        <AnimatePresence
          mode="wait"
          initial={false}
        >
          <motion.div
            key={activeTab}
            initial={{
              opacity: 0,
              x: 14,
            }}
            animate={{
              opacity: 1,
              x: 0,
            }}
            exit={{
              opacity: 0,
              x: -14,
            }}
            transition={{
              duration: 0.18,
              ease: "easeOut",
            }}
          >
            {renderPage()}
          </motion.div>
        </AnimatePresence>
      </main>

      <BottomNavigation
        activeTab={activeTab}
        onChange={setActiveTab}
      />
    </div>
  );
}
