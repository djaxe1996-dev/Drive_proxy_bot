export default function AppLogo() {
  return (
    <div className="flex items-center gap-3">
      <div
        className="
          flex
          h-11
          w-11
          items-center
          justify-center
          rounded-[14px]
          border
          border-violet-300/25
          bg-gradient-to-br
          from-violet-500
          to-cyan-400
          shadow-[0_12px_28px_rgba(124,58,237,0.24)]
        "
      >
        <span className="text-[22px] font-black italic text-white">
          D
        </span>
      </div>

      <div className="text-[19px] font-bold">
        DriveProxy
      </div>
    </div>
  );
}
