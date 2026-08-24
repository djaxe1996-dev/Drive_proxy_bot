export default function Card({
  children,
  className = "",
}) {
  return (
    <div
      className={`
        rounded-[18px]
        border
        border-white/[0.07]
        bg-[#11131b]/92
        shadow-[0_14px_36px_rgba(0,0,0,0.28)]
        backdrop-blur-xl
        ${className}
      `}
    >
      {children}
    </div>
  );
}
