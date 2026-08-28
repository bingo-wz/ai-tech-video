# JVM 运行时数据区口播稿事实核验

核验日期：2026-08-28

## 结论

口播稿中的核心技术陈述与 Java SE 25 官方规范及 Oracle JDK 25 文档一致。稿件刻意区分了规范定义与 HotSpot 实现，避免把“方法区”“元空间”“运行时常量池”错误画成三个并列区域。

## 逐项核验

| 口播中的陈述 | 核验结果 | 依据 |
| --- | --- | --- |
| JVM 运行时数据区与 Java 内存模型不是同一概念 | 通过 | JVMS 2.5 定义运行时数据区；JLS 17.4 单独定义 Java 内存模型与线程间动作 |
| JVM 级区域与线程私有区域的生命周期不同 | 通过 | JVMS 2.5 |
| 非 Native 方法执行时，程序计数器保存当前 JVM 指令地址；Native 方法下其值未定义 | 通过 | JVMS 2.5.1 |
| 每个线程有私有虚拟机栈；每次方法调用创建栈帧 | 通过 | JVMS 2.5.2、2.6 |
| 栈帧包含局部变量、操作数栈，并支持动态链接、返回和异常分派 | 通过 | JVMS 2.6、2.6.1 至 2.6.3 |
| 堆在线程间共享，类实例和数组从堆分配，堆由自动存储管理系统管理 | 通过 | JVMS 2.5.3 |
| 年轻代、老年代不是 JVMS 强制布局 | 通过 | JVMS 2.1、2.5.3；规范将运行时区域布局和垃圾收集算法留给实现者 |
| 方法区在线程间共享，保存类结构、运行时常量池、字段和方法数据及代码 | 通过 | JVMS 2.5.4 |
| 运行时常量池从方法区分配，不是与方法区并列的独立区域 | 通过 | JVMS 2.5.5 |
| HotSpot 从 JDK 8 起移除永久代，类元数据改在本地内存中分配 | 通过 | Oracle JDK 25 GC Tuning Guide，Class Metadata |
| 本地方法栈是否存在及其形式取决于实现 | 通过 | JVMS 2.5.6 |

## 官方来源

- [Java Virtual Machine Specification, Java SE 25, Chapter 2](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-2.html)
- [Java Language Specification, Java SE 25, 17.4 Memory Model](https://docs.oracle.com/javase/specs/jls/se25/html/jls-17.html#jls-17.4)
- [Oracle JDK 25 GC Tuning Guide, Class Metadata](https://docs.oracle.com/en/java/javase/25/gctuning/other-considerations.html#GUID-BE9587C9-7E81-43DD-A55B-F2F43448D0F1)

## 表达边界

- “办公楼”“公用区域”“工位”仅用于说明共享范围与生命周期，不代表规范规定了物理内存布局。
- “元空间承载类元数据”限定在 HotSpot，不外推为所有 JVM 的统一实现。
- 最后一段用于建立排查方向，不声称仅凭错误名称就能完成故障诊断。
