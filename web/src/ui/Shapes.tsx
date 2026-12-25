/** The violet and blue shapes behind the call card. */
export function Shapes({ className = 'shapes' }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 720 640" aria-hidden>
      <defs>
        <linearGradient id="shape-a" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#8fd0ff" /><stop offset="0.45" stopColor="#7f9bff" /><stop offset="1" stopColor="#6a4df5" /></linearGradient>
        <linearGradient id="shape-b" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#a99bff" /><stop offset="1" stopColor="#6fa8ff" /></linearGradient>
        <linearGradient id="shape-c" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#dcd6ff" /><stop offset="1" stopColor="#cfe2ff" /></linearGradient>
      </defs>
      <path d="M100 320C96 500 230 622 410 618C560 614 668 540 676 430C684 340 590 330 480 360C330 400 104 180 100 320Z" fill="url(#shape-c)" opacity="0.7" />
      <path d="M92 214C84 98 168 28 286 34C398 40 470 96 512 190C560 300 508 470 380 496C230 526 102 372 92 214Z" fill="url(#shape-a)" />
      <path d="M640 448C672 500 650 566 584 580C508 596 430 560 440 508C452 448 596 376 640 448Z" fill="url(#shape-b)" />
    </svg>
  );
}
