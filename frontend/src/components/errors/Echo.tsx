import { cn } from '@/lib/utils'

export type EchoPose = 'lost' | 'tangled' | 'repair' | 'offline'

const BODY_FILL = 'fill-[#4338CA] dark:fill-[#6366F1]'
const BODY_STROKE = 'stroke-[#4338CA] dark:stroke-[#6366F1]'
const INK_FILL = 'fill-[#1E1B4B] dark:fill-[#C7D2FE]'
const INK_STROKE = 'stroke-[#1E1B4B] dark:stroke-[#C7D2FE]'
const FACE_INK = '#1E1B4B'
const CABLE = 'stroke-[#0E7490] dark:stroke-[#22D3EE]'
const METAL = 'fill-[#64748B] dark:fill-[#94A3B8]'

const Star: React.FC<{ x: number; y: number; scale?: number }> = ({ x, y, scale = 1 }) => (
    <path
        transform={`translate(${x} ${y}) scale(${scale})`}
        d="M0 -11 L3 -3 L11 -2 L5 3 L7 11 L0 7 L-7 11 L-5 3 L-11 -2 L-3 -3 Z"
        fill="#F59E0B"
    />
)

const Arm: React.FC<{ x1: number; y1: number; x2: number; y2: number }> = props => (
    <line {...props} className={BODY_STROKE} strokeWidth={7} strokeLinecap="round" />
)

const Body: React.FC = () => (
    <>
        <path d="M-26 30 L-40 60 L-4 38 Z" className={BODY_FILL} />
        <rect x={-50} y={-42} width={100} height={82} rx={34} className={BODY_FILL} />
    </>
)

const Eyes: React.FC<{ pupils?: Array<[number, number]> }> = ({ pupils }) => (
    <>
        <ellipse cx={-17} cy={-6} rx={12} ry={14} fill="#FFFFFF" />
        <ellipse cx={17} cy={-6} rx={12} ry={14} fill="#FFFFFF" />
        {pupils?.map(([cx, cy]) => <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r={6} fill={FACE_INK} />)}
    </>
)

const Cheeks: React.FC = () => (
    <>
        <circle cx={-32} cy={12} r={5} fill="#22D3EE" opacity={0.7} />
        <circle cx={32} cy={12} r={5} fill="#22D3EE" opacity={0.7} />
    </>
)

const Legs: React.FC<{ spread?: number }> = ({ spread = 0 }) => (
    <>
        <line x1={-15} y1={38} x2={-17 - spread} y2={80} className={INK_STROKE} strokeWidth={5} strokeLinecap="round" />
        <line x1={15} y1={38} x2={17 - spread} y2={80} className={INK_STROKE} strokeWidth={5} strokeLinecap="round" />
        <ellipse cx={-22 - spread} cy={82} rx={10} ry={5} className={INK_FILL} />
        <ellipse cx={22 - spread} cy={82} rx={10} ry={5} className={INK_FILL} />
    </>
)

const Lost: React.FC = () => (
    <>
        <Legs />
        <Arm x1={-44} y1={-2} x2={-54} y2={-52} />
        <Arm x1={44} y1={-2} x2={54} y2={-52} />
        <Body />
        <Eyes pupils={[[-15, -12], [19, -12]]} />
        <Cheeks />
        <circle cx={0} cy={20} r={5} fill={FACE_INK} />
        <rect x={-62} y={-92} width={124} height={44} rx={3} fill="#FDE68A" stroke="#B45309" strokeWidth={1.5} />
        <line x1={-21} y1={-92} x2={-21} y2={-48} stroke="#B45309" strokeWidth={1} strokeDasharray="3 3" />
        <line x1={21} y1={-92} x2={21} y2={-48} stroke="#B45309" strokeWidth={1} strokeDasharray="3 3" />
        <path d="M-48 -60 C-30 -84 -5 -56 12 -78 S 40 -66 48 -82" fill="none" stroke="#0E7490" strokeWidth={2} strokeDasharray="4 3" />
        <path d="M43 -87 L53 -77 M53 -87 L43 -77" stroke="#DC2626" strokeWidth={3} strokeLinecap="round" />
        <circle cx={62} cy={-108} r={13} fill="#FFFFFF" className={BODY_STROKE} strokeWidth={2} />
        <path d="M57 -112 C57 -120 68 -120 67 -112 C67 -107 62 -107 62 -102" fill="none" className={BODY_STROKE} strokeWidth={2.5} strokeLinecap="round" />
        <circle cx={62} cy={-97} r={1.8} className={BODY_FILL} />
    </>
)

const Tangled: React.FC = () => (
    <>
        <Legs spread={3} />
        <Body />
        <Eyes />
        {[-17, 17].map(cx => (
            <g key={cx}>
                <circle cx={cx} cy={-6} r={7} fill="none" stroke={FACE_INK} strokeWidth={2} />
                <circle cx={cx} cy={-6} r={2.5} fill={FACE_INK} />
            </g>
        ))}
        <path d="M-10 22 Q-5 16 0 22 T10 22" fill="none" stroke={FACE_INK} strokeWidth={2.5} strokeLinecap="round" />
        {['M-74 -4 C-40 40 30 -40 70 6', 'M-66 34 C-30 -12 40 52 72 24', 'M-62 -30 C-20 -58 30 -10 64 -40'].map(d => (
            <path key={d} d={d} fill="none" className={CABLE} strokeWidth={6} strokeLinecap="round" />
        ))}
        <rect x={64} y={-50} width={18} height={14} rx={2} className={METAL} />
        <line x1={82} y1={-46} x2={90} y2={-46} className="stroke-[#64748B] dark:stroke-[#94A3B8]" strokeWidth={2.5} />
        <line x1={82} y1={-40} x2={90} y2={-40} className="stroke-[#64748B] dark:stroke-[#94A3B8]" strokeWidth={2.5} />
        <Star x={-40} y={-61} />
        <Star x={28} y={-71} scale={0.8} />
        <Star x={-4} y={-85} scale={0.65} />
    </>
)

const Repair: React.FC = () => (
    <>
        <Legs />
        <Arm x1={-44} y1={6} x2={-62} y2={30} />
        <Arm x1={44} y1={2} x2={64} y2={-22} />
        <line x1={64} y1={-22} x2={80} y2={-52} stroke="#94A3B8" strokeWidth={7} strokeLinecap="round" />
        <path d="M72 -58 A11 11 0 1 1 92 -50 L86 -54 L82 -62 Z" fill="#94A3B8" />
        <Body />
        <path d="M-38 -38 A38 34 0 0 1 38 -38 Z" fill="#F59E0B" />
        <rect x={-54} y={-44} width={108} height={9} rx={4} fill="#D97706" />
        <rect x={-5} y={-70} width={10} height={26} rx={3} fill="#D97706" />
        <Eyes pupils={[[-15, -5]]} />
        <path d="M8 -6 Q17 -12 26 -6" fill="none" stroke={FACE_INK} strokeWidth={3} strokeLinecap="round" />
        <Cheeks />
        <path d="M-12 16 Q0 28 12 16" fill="none" stroke={FACE_INK} strokeWidth={3} strokeLinecap="round" />
    </>
)

const Offline: React.FC = () => (
    <>
        <Legs />
        <Arm x1={-44} y1={4} x2={-58} y2={30} />
        <Arm x1={44} y1={6} x2={56} y2={32} />
        <path d="M-60 28 C-70 0 -74 -20 -60 -40" fill="none" className={CABLE} strokeWidth={5} strokeLinecap="round" />
        <path d="M56 34 C70 50 76 70 70 88" fill="none" className={CABLE} strokeWidth={5} strokeLinecap="round" />
        <rect x={-66} y={28} width={16} height={13} rx={2} className={METAL} />
        <line x1={-62} y1={41} x2={-62} y2={49} className="stroke-[#64748B] dark:stroke-[#94A3B8]" strokeWidth={2.5} />
        <line x1={-54} y1={41} x2={-54} y2={49} className="stroke-[#64748B] dark:stroke-[#94A3B8]" strokeWidth={2.5} />
        <rect x={48} y={24} width={16} height={13} rx={2} fill="#475569" />
        <circle cx={52} cy={30} r={1.8} fill="#E2E8F0" />
        <circle cx={60} cy={30} r={1.8} fill="#E2E8F0" />
        <Body />
        <path d="M-28 -26 L-8 -20 M28 -26 L8 -20" stroke={FACE_INK} strokeWidth={3} strokeLinecap="round" />
        <Eyes pupils={[[-17, 1], [17, 1]]} />
        <ellipse cx={-27} cy={10} rx={3} ry={5} fill="#7DD3FC" />
        <path d="M-12 24 Q0 14 12 24" fill="none" stroke={FACE_INK} strokeWidth={3} strokeLinecap="round" />
    </>
)

const POSES: Record<EchoPose, React.FC> = { lost: Lost, tangled: Tangled, repair: Repair, offline: Offline }

interface EchoProps {
    pose: EchoPose
    className?: string
}

export const Echo: React.FC<EchoProps> = ({ pose, className }) => {
    const Pose = POSES[pose]
    return (
        <svg viewBox="-100 -125 200 225" className={cn('overflow-visible', className)} aria-hidden="true" focusable="false">
            <ellipse cx={0} cy={92} rx={42} ry={6} className="fill-[#1E1B4B] dark:fill-black" opacity={0.15} />
            <g className="motion-safe:animate-[echo-float_3.5s_ease-in-out_infinite]">
                <Pose />
            </g>
        </svg>
    )
}
