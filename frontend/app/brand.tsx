import Image from "next/image";

export function BrandLogoMark({ size = 44 }: { size?: number }) {
  return (
    <span className="brand-logo-seal" style={{ width: size, height: size }}>
      <Image
        src="/chinar-logo.png"
        alt="Chinar Hospitality & Catering Service"
        width={size}
        height={size}
        unoptimized
        priority
        className="brand-logo-img"
      />
    </span>
  );
}

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <div className={`brand-lockup ${compact ? "compact" : ""}`}>
      <BrandLogoMark size={compact ? 42 : 48} />
      {!compact && (
        <div className="brand-text">
          <span className="brand-name">Chinar</span>
          <span className="brand-sub">Hospitality &amp; Catering Service</span>
        </div>
      )}
    </div>
  );
}
