import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig
} from "remotion";
import type {Timeline} from "./types";

const COLORS = {
  cyan: "#63D8FF",
  purple: "#A78BFA",
  green: "#62E6A7",
  amber: "#FFD166",
  red: "#FF7085",
  ink: "#0A0F1D",
  panel: "#11192D",
  text: "#F5F7FF",
  muted: "#9AA6C2"
};

const clamp = {extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const};
const fade = (phase: number, from = 0, to = 0.18) => interpolate(phase, [from, to], [0, 1], clamp);
const draw = (phase: number, from = 0.05, to = 0.7) => `${interpolate(phase, [from, to], [0, 100], clamp)}%`;

const Label: React.FC<{children: React.ReactNode; color?: string; className?: string}> = ({children, color, className}) => (
  <div className={`manim-label ${className ?? ""}`} style={{color: color ?? COLORS.text}}>{children}</div>
);

const Box: React.FC<{
  x: number; y: number; w: number; h: number; color: string; children: React.ReactNode;
  opacity?: number; glow?: boolean; dashed?: boolean;
}> = ({x, y, w, h, color, children, opacity = 1, glow = false, dashed = false}) => (
  <div className="manim-box" style={{left: x, top: y, width: w, height: h, borderColor: color, opacity,
    borderStyle: dashed ? "dashed" : "solid", boxShadow: glow ? `0 0 34px ${color}38, inset 0 0 32px ${color}14` : undefined}}>
    {children}
  </div>
);

const Arrow: React.FC<{x1: number; y1: number; x2: number; y2: number; color: string; progress: number; dashed?: boolean}> =
({x1, y1, x2, y2, color, progress, dashed = false}) => {
  const angle = Math.atan2(y2 - y1, x2 - x1) * 180 / Math.PI;
  const length = Math.hypot(x2 - x1, y2 - y1) * Math.max(0, Math.min(1, progress));
  return <>
    <div className="manim-arrow-line" style={{left: x1, top: y1, width: length, borderColor: color,
      transform: `rotate(${angle}deg)`, borderTopStyle: dashed ? "dashed" : "solid"}} />
    {progress > 0.92 ? <div className="manim-arrow-head" style={{left: x2 - 10, top: y2 - 10,
      borderLeftColor: color, transform: `rotate(${angle}deg)`}} /> : null}
  </>;
};

const regionData = [
  ["pc", "程序计数器", COLORS.amber],
  ["stack", "Java 栈", COLORS.cyan],
  ["native", "本地方法栈", COLORS.purple],
  ["heap", "堆", COLORS.green],
  ["method", "方法区", COLORS.red]
] as const;

const MiniMap: React.FC<{focus: string; phase: number}> = ({focus, phase}) => (
  <div className="manim-minimap" style={{opacity: fade(phase, 0, 0.25)}}>
    <div className="minimap-title">JVM 运行时数据区</div>
    <div className="minimap-grid">
      {regionData.map(([id, label, color]) => <div key={id} className="minimap-node" style={{
        borderColor: color, color: focus === id || focus === "all" ? COLORS.text : COLORS.muted,
        opacity: focus === id || focus === "all" ? 1 : 0.32,
        background: focus === id ? `${color}22` : "transparent",
        boxShadow: focus === id ? `0 0 18px ${color}44` : undefined
      }}>{label}</div>)}
    </div>
  </div>
);

const HookScene: React.FC<{phase: number}> = ({phase}) => {
  const split = interpolate(phase, [0.38, 0.68], [0, 1], clamp);
  return <>
    <div className="hook-question" style={{opacity: fade(phase), transform: `translateY(${(1 - fade(phase)) * 26}px)`}}>
      JVM 的<span style={{color: COLORS.amber}}>内存模型</span>有哪些？
    </div>
    <div className="strike" style={{width: draw(phase, 0.22, 0.42), opacity: fade(phase, 0.18, 0.35)}} />
    <div className="split-card" style={{left: interpolate(split, [0, 1], [610, 260]), opacity: split}}>
      <div className="card-kicker" style={{color: COLORS.cyan}}>结构地图</div>
      <div>JVM 运行时数据区</div>
      <small>堆、栈、方法区……在哪里？</small>
    </div>
    <div className="not-equal" style={{opacity: split}}>≠</div>
    <div className="split-card" style={{left: interpolate(split, [0, 1], [610, 1080]), opacity: split}}>
      <div className="card-kicker" style={{color: COLORS.purple}}>并发规则</div>
      <div>Java 内存模型（JMM）</div>
      <small>线程之间怎样看见彼此的写入？</small>
    </div>
  </>;
};

const MapScene: React.FC<{phase: number; frame: number}> = ({phase, frame}) => {
  const build = fade(phase, 0, 0.32);
  const dots = [0, 1, 2].map((i) => 360 + ((frame * 2.4 + i * 240) % 720));
  return <>
    <Label color={COLORS.muted} className="scene-eyebrow">把 JVM 想成一栋办公楼</Label>
    <div className="building" style={{opacity: build, clipPath: `inset(${(1 - build) * 50}% 0 0 0)`}}>
      <div className="building-title">JVM</div>
      <div className="private-floor">
        <span>线程 A 工位</span><span>线程 B 工位</span><span>线程 C 工位</span>
      </div>
      <div className="shared-floor">
        <div style={{borderColor: COLORS.green}}>堆 · 对象大厅</div>
        <div style={{borderColor: COLORS.red}}>方法区 · 类资料室</div>
      </div>
      {dots.map((x, i) => <div key={i} className="thread-dot" style={{left: x, background: [COLORS.cyan, COLORS.purple, COLORS.amber][i]}} />)}
    </div>
    <div className="map-caption private-caption" style={{opacity: fade(phase, 0.32, 0.55)}}>每个线程各有一套</div>
    <div className="map-caption shared-caption" style={{opacity: fade(phase, 0.5, 0.72)}}>所有线程共同使用</div>
  </>;
};

const PcScene: React.FC<{phase: number; frame: number}> = ({phase, frame}) => {
  const active = Math.floor(frame / 28) % 5;
  const lines = ["aload_0", "getfield #12", "iconst_1", "iadd", "putfield #12"];
  return <>
    <Label color={COLORS.amber} className="focus-title">程序计数器</Label>
    <Label color={COLORS.muted} className="focus-subtitle">线程恢复执行位置的线索</Label>
    <Box x={250} y={330} w={860} h={470} color={COLORS.amber} glow>
      <div className="instruction-list">
        {lines.map((line, i) => <div key={line} className={i === active ? "instruction active" : "instruction"}>
          <span>{String(i + 24).padStart(2, "0")}</span>{line}
        </div>)}
      </div>
    </Box>
    <Arrow x1={1160} y1={425 + active * 65} x2={1310} y2={425 + active * 65} color={COLORS.amber} progress={fade(phase, 0.15, 0.45)} />
    <Box x={1320} y={345} w={340} h={190} color={COLORS.amber} glow>
      <b>PC</b><strong>{24 + active}</strong><small>当前 JVM 指令地址</small>
    </Box>
    <div className="native-note" style={{opacity: fade(phase, 0.58, 0.82)}}>
      执行 Native 方法时：<span>值未定义</span>
    </div>
  </>;
};

const StackScene: React.FC<{phase: number}> = ({phase}) => {
  const count = Math.max(1, Math.ceil(interpolate(phase, [0.08, 0.42], [1, 4], clamp)));
  const detail = fade(phase, 0.44, 0.7);
  return <>
    <Label color={COLORS.cyan} className="focus-title">Java 虚拟机栈</Label>
    <Label color={COLORS.muted} className="focus-subtitle">一次方法调用，对应一个栈帧</Label>
    <div className="stack-column">
      {["main()", "query()", "service()", "repository()"].slice(0, count).map((name, i) =>
        <div className="stack-frame" key={name} style={{borderColor: COLORS.cyan, transform: `translateY(${(count - i - 1) * -3}px)`}}>
          <span>栈帧 {i + 1}</span><b>{name}</b>
        </div>)}
    </div>
    <Arrow x1={910} y1={570} x2={1060} y2={570} color={COLORS.cyan} progress={detail} />
    <Box x={1080} y={310} w={570} h={510} color={COLORS.cyan} opacity={detail} glow>
      <div className="frame-detail"><b>当前栈帧</b>
        <div>局部变量表</div><div>操作数栈</div><div>动态链接</div><div>方法返回信息</div>
      </div>
    </Box>
    <div className="overflow-label" style={{opacity: fade(phase, 0.76, 0.95)}}>调用过深 → <span>StackOverflowError</span></div>
  </>;
};

const HeapScene: React.FC<{phase: number; frame: number}> = ({phase, frame}) => {
  const arrow = fade(phase, 0.18, 0.45);
  const pulse = 0.7 + Math.sin(frame / 15) * 0.15;
  return <>
    <Label color={COLORS.green} className="focus-title">堆</Label>
    <Label color={COLORS.muted} className="focus-subtitle">对象实例与数组，由所有线程共享</Label>
    <Box x={240} y={365} w={390} h={320} color={COLORS.cyan}>
      <div className="tiny-stack"><b>栈帧</b><div>userRef</div><div>listRef</div></div>
    </Box>
    <Arrow x1={630} y1={485} x2={850} y2={420} color={COLORS.green} progress={arrow} />
    <Arrow x1={630} y1={575} x2={880} y2={650} color={COLORS.green} progress={arrow} />
    <Box x={820} y={275} w={820} h={520} color={COLORS.green} glow>
      <div className="heap-object object-one" style={{borderColor: COLORS.green}}>User<br/><small>对象实例</small></div>
      <div className="heap-object object-two" style={{borderColor: COLORS.green}}>Object[]<br/><small>数组</small></div>
      <div className="gc-ring" style={{opacity: fade(phase, 0.5, 0.75), transform: `rotate(${frame * 0.35}deg) scale(${pulse})`}}>GC</div>
    </Box>
    <div className="generation-note" style={{opacity: fade(phase, 0.72, 0.95)}}>
      年轻代 / 老年代 <span>是收集器的组织方式，不是规范固定形状</span>
    </div>
  </>;
};

const MethodScene: React.FC<{phase: number}> = ({phase}) => {
  const shift = fade(phase, 0.48, 0.75);
  return <>
    <Label color={COLORS.red} className="focus-title">方法区</Label>
    <Label color={COLORS.muted} className="focus-subtitle">规范里的逻辑概念</Label>
    <Box x={230} y={300} w={760} h={520} color={COLORS.red} glow>
      <div className="class-blueprint">
        <b>Class&lt;OrderService&gt;</b>
        <div>类结构 · 字段 · 方法</div>
        <div>方法与构造器代码</div>
        <div className="constant-pool">运行时常量池<br/><small>内存仍从方法区分配</small></div>
      </div>
    </Box>
    <div className="implementation-track">
      <div className="impl-box perm" style={{opacity: 1 - shift, transform: `translateX(${shift * -120}px)`}}>JDK 7<br/><b>永久代</b></div>
      <Arrow x1={1160} y1={545} x2={1380} y2={545} color={COLORS.purple} progress={shift} />
      <div className="impl-box meta" style={{opacity: shift, transform: `translateX(${(1 - shift) * 120}px)`}}>JDK 8+<br/><b>元空间</b><small>本地内存</small></div>
    </div>
    <div className="not-parallel" style={{opacity: fade(phase, 0.78, 0.96)}}>方法区 ≠ 与元空间并列的另一块内存</div>
  </>;
};

const NativeScene: React.FC<{phase: number}> = ({phase}) => {
  const bridge = fade(phase, 0.15, 0.55);
  return <>
    <Label color={COLORS.purple} className="focus-title">本地方法栈</Label>
    <Label color={COLORS.muted} className="focus-subtitle">服务 Native 方法，由 JVM 实现决定</Label>
    <Box x={250} y={355} w={500} h={330} color={COLORS.cyan} glow><div className="bridge-box">Java 方法<br/><small>虚拟机栈</small></div></Box>
    <Arrow x1={760} y1={520} x2={1140} y2={520} color={COLORS.purple} progress={bridge} dashed />
    <div className="jni-label" style={{opacity: bridge}}>JNI / Native bridge</div>
    <Box x={1160} y={355} w={500} h={330} color={COLORS.purple} opacity={bridge} glow><div className="bridge-box">Native 方法<br/><small>本地方法栈</small></div></Box>
    <div className="optional-note" style={{opacity: fade(phase, 0.62, 0.88)}}>规范允许某些 JVM 实现不提供它</div>
  </>;
};

const SummaryScene: React.FC<{phase: number}> = ({phase}) => {
  const appear = fade(phase, 0, 0.35);
  return <>
    <Label color={COLORS.text} className="summary-title">一张图记住：谁私有，谁共享</Label>
    <div className="summary-group private-group" style={{opacity: appear}}><div className="group-title">线程私有</div>
      <div className="summary-nodes">{regionData.slice(0, 3).map(([id, label, color], i) =>
        <div key={id} style={{borderColor: color, transform: `translateY(${(1 - fade(phase, i * 0.06, 0.3 + i * 0.06)) * 26}px)`}}>{label}</div>)}</div>
    </div>
    <div className="summary-group shared-group" style={{opacity: appear}}><div className="group-title">线程共享</div>
      <div className="summary-nodes">{regionData.slice(3).map(([id, label, color], i) =>
        <div key={id} style={{borderColor: color, transform: `translateY(${(1 - fade(phase, 0.25 + i * 0.08, 0.55 + i * 0.08)) * 26}px)`}}>{label}</div>)}</div>
    </div>
    <div className="error-row" style={{opacity: fade(phase, 0.55, 0.82)}}>
      <span style={{color: COLORS.cyan}}>栈溢出</span><span>→</span>
      <span style={{color: COLORS.green}}>堆空间不足</span><span>→</span>
      <span style={{color: COLORS.red}}>元空间不足</span>
    </div>
    <div className="final-line" style={{opacity: fade(phase, 0.76, 0.96)}}>先放回对应区域，排查方向就不会混在一起</div>
  </>;
};

export const JVMManimExplainer: React.FC<Timeline> = (timeline) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const timeMs = frame * 1000 / fps;
  let index = timeline.events.findIndex((event) => timeMs >= event.start_ms && timeMs < event.end_ms);
  if (index < 0) index = timeline.events.length - 1;
  const event = timeline.events[index];
  const phase = (timeMs - event.start_ms) / Math.max(1, event.end_ms - event.start_ms);
  const focus = ["none", "all", "pc", "stack", "heap", "method", "native", "all"][index] ?? "all";
  const entrance = spring({frame: Math.max(0, frame - Math.floor(event.start_ms * fps / 1000)), fps, config: {damping: 20, stiffness: 120}});
  const scenes = [HookScene, MapScene, PcScene, StackScene, HeapScene, MethodScene, NativeScene, SummaryScene];
  const Scene = scenes[index] ?? SummaryScene;
  return <AbsoluteFill className="manim-canvas">
    <div className="manim-stars" />
    <div className="manim-topline"><span>JVM 运行时数据区</span><b>{String(index + 1).padStart(2, "0")}</b></div>
    {index > 0 ? <MiniMap focus={focus} phase={Math.min(1, phase + 0.2)} /> : null}
    <div className="manim-stage" style={{opacity: entrance, transform: `scale(${0.985 + entrance * 0.015})`}}>
      <Scene phase={Math.max(0, Math.min(1, phase))} frame={frame} />
    </div>
    <div className="manim-chapter">{event.title}</div>
    <div className="manim-progress"><div style={{width: `${((frame + 1) / durationInFrames) * 100}%`}} /></div>
  </AbsoluteFill>;
};
