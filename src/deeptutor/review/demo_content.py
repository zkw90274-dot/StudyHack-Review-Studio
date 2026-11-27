"""Self-authored demo course: 抽样与重建 (sampling and reconstruction).

The three specs are original teaching material, written for the competition
demo rather than copied from a textbook. They deliberately exercise every
blocking QA gate: multiple item kinds, sourced concepts and formulas, inline
math with escaped comparison operators, and two deterministic plot figures.

Only public ReviewSpec fields are used; no external assets or URLs.
"""

from __future__ import annotations

from deeptutor.review.models import (
    Answer,
    Concept,
    FigureBlock,
    FigureSpec,
    Formula,
    Item,
    ItemBlock,
    Option,
    ProseBlock,
    ReviewPlan,
    ReviewSpec,
    Section,
    SourceRef,
)

DEMO_KB = "demo-sample"


def _source(spec_id: str, snippet: str) -> SourceRef:
    """Build the single self-authored source shared by one demo spec."""
    return SourceRef(
        id=f"demo:{spec_id}",
        kind="doc",
        title="自编样课",
        kb=DEMO_KB,
        ref=spec_id,
        snippet=snippet,
    )


def _plan() -> ReviewPlan:
    return ReviewPlan(
        daily_minutes=8,
        target_retention=0.9,
        timezone="Asia/Shanghai",
    )


def _sampling_spec() -> ReviewSpec:
    spec_id = "demo-sampling"
    source_id = f"demo:{spec_id}"
    source = _source(
        spec_id,
        "自编样课：理想冲激串采样把连续信号变为离散样值，"
        "其频谱是原频谱以采样频率为周期的重复。",
    )

    concepts = [
        Concept(
            id="c-signal-spectrum",
            name="信号频谱",
            aliases=["频谱"],
            definition=(
                "信号在频域中的表示，幅度谱描述各频率分量的强弱；"
                "带限信号在某个最高频率之外频谱为零。"
            ),
            formulas=[
                Formula(
                    latex=r"X(j\Omega)=\int_{-\infty}^{\infty}x(t)e^{-j\Omega t}\,dt",
                    conditions="连续时间信号绝对可积",
                    variables={
                        "$x(t)$": "连续时间信号",
                        r"$X(j\Omega)$": "信号的频谱",
                        r"$\Omega$": "角频率 / rad/s",
                    },
                    source_ids=[source_id],
                )
            ],
            difficulty="easy",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="频谱描述信号各频率分量的强弱分布。",
        ),
        Concept(
            id="c-impulse-sampling",
            name="冲激串采样",
            definition="用周期冲激串与连续信号相乘，得到只在采样时刻取值的采样信号。",
            formulas=[
                Formula(
                    latex=(
                        r"p(t)=\sum_{n=-\infty}^{\infty}\delta(t-nT_s),"
                        r"\quad x_s(t)=x(t)p(t)"
                    ),
                    conditions="理想采样，采样周期为 $T_s$",
                    variables={
                        "$T_s$": "采样周期 / s",
                        "$x_s(t)$": "采样信号",
                    },
                    source_ids=[source_id],
                )
            ],
            difficulty="easy",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="理想采样是信号与周期冲激串的乘积。",
        ),
        Concept(
            id="c-sampling-spectrum",
            name="采样信号频谱",
            definition="采样信号的频谱是原信号频谱以采样角频率为周期搬移并叠加的结果。",
            formulas=[
                Formula(
                    latex=(
                        r"X_s(j\Omega)=\frac{1}{T_s}\sum_{k=-\infty}^{\infty}"
                        r"X\left(j(\Omega-k\Omega_s)\right)"
                    ),
                    conditions=r"理想冲激串采样，采样角频率为 $\Omega_s$",
                    variables={
                        r"$X_s(j\Omega)$": "采样信号的频谱",
                        r"$\Omega_s$": "采样角频率 / rad/s",
                    },
                    source_ids=[source_id],
                )
            ],
            difficulty="medium",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="采样使原频谱按采样频率周期复制。",
        ),
        Concept(
            id="c-nyquist-theorem",
            name="奈奎斯特采样定理",
            aliases=["采样定理"],
            definition=(
                "对最高频率为 $f_m$ 的带限信号，若采样频率严格大于两倍最高频率，"
                "则可由采样值无失真恢复原信号。"
            ),
            formulas=[
                Formula(
                    latex=r"f_s \gt 2f_m",
                    conditions="信号严格带限于 $f_m$，重建使用理想低通滤波器",
                    variables={
                        "$f_s$": "采样频率 / Hz",
                        "$f_m$": "信号最高频率 / Hz",
                    },
                    source_ids=[source_id],
                )
            ],
            difficulty="medium",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="采样频率必须严格超过最高频率的两倍。",
        ),
    ]

    items = [
        Item(
            id="demo-sampling-q1",
            concept_ids=["c-nyquist-theorem"],
            kind="single_choice",
            stem=(
                r"连续时间信号 $x(t)$ 的频谱 $X(j\Omega)$ 非零的最高角频率为 "
                r"$\Omega_m$。理想冲激串采样的采样周期为 $T_s$，下列哪个条件"
                "能保证不发生频谱混叠？"
            ),
            options=[
                Option(label="A", text=r"$T_s \lt \frac{\pi}{\Omega_m}$"),
                Option(label="B", text=r"$T_s \gt \frac{\pi}{\Omega_m}$"),
                Option(label="C", text=r"$T_s = \frac{2\pi}{\Omega_m}$"),
                Option(label="D", text=r"$T_s$ 可以任意取值"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                r"正确选项是$T_s \lt \frac{\pi}{\Omega_m}$。采样角频率与采样周期的"
                r"关系为 $\Omega_s=\frac{2\pi}{T_s}$，奈奎斯特条件 "
                r"$f_s \gt 2f_m$ 等价于 $\Omega_s \gt 2\Omega_m$，代入后得到 "
                r"$T_s \lt \frac{\pi}{\Omega_m}$。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-sampling-q2",
            concept_ids=["c-sampling-spectrum"],
            kind="single_choice",
            stem="理想冲激串采样后，采样信号的频谱由什么构成？",
            options=[
                Option(
                    label="A",
                    text=(
                        r"原信号频谱以 $\Omega_s$ 为周期重复出现，并按 "
                        r"$\frac{1}{T_s}$ 缩放"
                    ),
                ),
                Option(label="B", text="原信号频谱被理想低通滤波后只剩基带"),
                Option(
                    label="C",
                    text=r"原信号频谱沿频率轴压缩为原来的 $\frac{1}{T_s}$",
                ),
                Option(label="D", text="原信号频谱被搬移到零频并取实部"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                r"正确选项是原信号频谱以 $\Omega_s$ 为周期重复出现，并按 "
                r"$\frac{1}{T_s}$ 缩放。时域相乘对应频域卷积，周期冲激串的频谱"
                r"是间隔为 $\Omega_s$ 的冲激串，因此原频谱被搬移、叠加并乘以 "
                r"$\frac{1}{T_s}$。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-sampling-q3",
            concept_ids=["c-nyquist-theorem"],
            kind="single_choice",
            stem=(
                "某带限信号最高频率为 $f_m$，若采样频率恰好等于 $2f_m$，"
                "对于含有 $f_m$ 分量的信号会出现什么情况？"
            ),
            options=[
                Option(
                    label="A",
                    text=(
                        "基带频谱与相邻搬移频谱在边界处相接，"
                        "理想恢复仍要求严格大于两倍最高频率"
                    ),
                ),
                Option(label="B", text="一定可以无失真恢复全部频率分量"),
                Option(label="C", text="采样后信号功率变为零"),
                Option(label="D", text="频谱周期变为原来的一半"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                "正确选项是基带频谱与相邻搬移频谱在边界处相接，"
                "理想恢复仍要求严格大于两倍最高频率。当 $f_s=2f_m$ 时，"
                "基带副本的右边界与相邻副本的左边界都落在 $f_m$ 处，"
                r"理想低通无法把两者分开；因此工程上取 $f_s \gt 2f_m$。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-sampling-q4",
            concept_ids=["c-nyquist-theorem"],
            kind="numeric",
            stem=(
                "某带限信号的最高频率为 $4$ kHz。若取两倍最高频率作为"
                "奈奎斯特速率，该速率是多少 kHz？"
            ),
            answer=Answer(value=8.0, tolerance=0.0),
            explanation=(
                "奈奎斯特速率为 8 kHz，即最高频率 $4$ kHz 的两倍；"
                "实际采样频率还必须严格高于该值。"
            ),
            difficulty="easy",
            source_ids=[source_id],
        ),
        Item(
            id="demo-sampling-q5",
            concept_ids=["c-sampling-spectrum"],
            kind="short_answer",
            stem=(
                "为什么理想冲激串采样后，频谱会以采样角频率为周期重复？"
                "请从时域相乘与频域卷积的角度回答。"
            ),
            answer=Answer(
                text=(
                    r"时域中采样信号是原信号与周期冲激串的乘积，频域中对应"
                    r"两者频谱的卷积；冲激串的频谱仍是间隔为 $\Omega_s$ 的"
                    r"冲激串，因此卷积把原频谱搬移到 $\Omega_s$ 的各个整数"
                    r"倍处并叠加。"
                )
            ),
            explanation=(
                r"从时域看，理想采样就是相乘；从频域看，时域相乘对应频域"
                r"卷积。时域中采样信号是原信号与周期冲激串的乘积，频域中"
                r"对应两者频谱的卷积；冲激串的频谱仍是间隔为 $\Omega_s$ 的"
                r"冲激串，因此卷积把原频谱搬移到 $\Omega_s$ 的各个整数倍处"
                r"并叠加。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-sampling-q6",
            concept_ids=["c-nyquist-theorem"],
            kind="short_answer",
            stem="若采样频率低于两倍最高频率，频谱会发生什么变化？",
            answer=Answer(
                text=(
                    "相邻的频谱副本会发生重叠，高频分量被折叠到低频位置，"
                    "无法再由理想低通滤波器分离。"
                )
            ),
            explanation=(
                r"当 $f_s \lt 2f_m$ 时，相邻的频谱副本会发生重叠，"
                "高频分量被折叠到低频位置，无法再由理想低通滤波器分离。"
                "这正是混叠，后续滤波无法区分折叠分量与原低频分量。"
            ),
            difficulty="easy",
            source_ids=[source_id],
        ),
    ]

    figure = FigureSpec(
        id="fig-sampling-spectrum",
        kind="plot",
        title="理想采样后的频谱搬移",
        caption=(
            "带限信号经冲激串采样后，频谱以采样频率为周期重复；"
            "基带副本与相邻副本之间留有不重叠的间隔。"
        ),
        points=[
            (-18.0, 0.0),
            (-16.0, 1.0),
            (-14.0, 0.0),
            (-10.0, 0.0),
            (-8.0, 1.0),
            (-6.0, 0.0),
            (-2.0, 0.0),
            (0.0, 1.0),
            (2.0, 0.0),
            (6.0, 0.0),
            (8.0, 1.0),
            (10.0, 0.0),
            (14.0, 0.0),
            (16.0, 1.0),
            (18.0, 0.0),
        ],
        x_label="频率 / kHz",
        y_label="相对幅度",
        source_ids=[source_id],
    )

    section = Section(
        id=f"sec-{spec_id}",
        title="抽样与重建 · 采样定理",
        concept_ids=[concept.id for concept in concepts],
        blocks=[
            ProseBlock(
                text=(
                    "本课从连续时间信号的频谱出发，说明冲激串采样如何在频域"
                    "产生周期副本，并给出奈奎斯特条件。先看时域相乘，再看"
                    "频域卷积，最后用频谱图确认副本之间的间隔。"
                )
            ),
            FigureBlock(figure_id=figure.id),
            *[ItemBlock(item_id=item.id) for item in items],
        ],
    )

    return ReviewSpec(
        id=spec_id,
        kb_ids=[DEMO_KB],
        language="zh",
        title="抽样与重建 · 采样定理",
        plan=_plan(),
        concepts=concepts,
        sections=[section],
        figures=[figure],
        items=items,
        sources={source.id: source},
    )


def _aliasing_spec() -> ReviewSpec:
    spec_id = "demo-aliasing"
    source_id = f"demo:{spec_id}"
    source = _source(
        spec_id,
        "自编样课：采样频率不足时，相邻频谱副本重叠，"
        "高频分量折叠为低频假象。",
    )

    concepts = [
        Concept(
            id="c-aliasing",
            name="混叠",
            aliases=["频谱混叠"],
            definition=(
                "采样频率不满足奈奎斯特条件时，相邻频谱副本重叠，"
                "高频分量被错误映射到低频位置的现象。"
            ),
            formulas=[
                Formula(
                    latex=r"f_a=\vert{}f_0-kf_s\vert{}",
                    conditions="k 为使结果落在零到折叠频率之间的整数",
                    variables={
                        "$f_0$": "原信号频率 / Hz",
                        "$f_a$": "观测到的混叠频率 / Hz",
                    },
                    source_ids=[source_id],
                )
            ],
            difficulty="medium",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="频谱副本重叠后高频伪装成低频。",
        ),
        Concept(
            id="c-folding-frequency",
            name="折叠频率",
            aliases=["奈奎斯特频率"],
            definition=(
                "采样频率的一半；高于折叠频率的分量会折叠到基带内，"
                "因此它是无混叠保留的最高频率。"
            ),
            formulas=[
                Formula(
                    latex=r"f_F=\frac{f_s}{2}",
                    conditions="均匀采样的基带范围",
                    variables={"$f_F$": "折叠频率 / Hz", "$f_s$": "采样频率 / Hz"},
                    source_ids=[source_id],
                )
            ],
            difficulty="easy",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="折叠频率等于采样频率的一半。",
        ),
        Concept(
            id="c-anti-alias-filter",
            name="抗混叠滤波器",
            definition="采样前使用的低通滤波器，用于把信号带宽限制在折叠频率以下。",
            formulas=[
                Formula(
                    latex=r"f_c \lt \frac{f_s}{2}",
                    conditions="滤波器截止频率低于折叠频率",
                    variables={"$f_c$": "低通截止频率 / Hz"},
                    source_ids=[source_id],
                )
            ],
            difficulty="medium",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="采样前限带是抑制混叠的根本手段。",
        ),
        Concept(
            id="c-aliasing-observation",
            name="混叠观测",
            definition=(
                "欠采样后，示波器或数字频谱上看到的频率不是原频率，"
                "而是折叠到基带后的等效频率。"
            ),
            formulas=[],
            difficulty="medium",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="欠采样会把高频读数改写成低频读数。",
        ),
    ]

    items = [
        Item(
            id="demo-aliasing-q1",
            concept_ids=["c-aliasing"],
            kind="single_choice",
            stem="对最高频率为 $f_m$ 的带限信号，下列哪种情况会产生混叠？",
            options=[
                Option(label="A", text=r"$f_s \lt 2f_m$"),
                Option(label="B", text=r"$f_s \gt 2f_m$"),
                Option(label="C", text=r"$f_s = 4f_m$"),
                Option(label="D", text=r"$f_s$ 可以任意大"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                r"正确选项是$f_s \lt 2f_m$。奈奎斯特条件要求采样频率严格"
                r"大于信号最高频率的两倍；低于该值时，相邻频谱副本会重叠，"
                r"产生混叠。"
            ),
            difficulty="easy",
            source_ids=[source_id],
        ),
        Item(
            id="demo-aliasing-q2",
            concept_ids=["c-folding-frequency"],
            kind="single_choice",
            stem="采样频率为 $f_s$ 时，基带内可无混叠保留的最高频率是多少？",
            options=[
                Option(label="A", text=r"$\frac{f_s}{2}$"),
                Option(label="B", text=r"$f_s$"),
                Option(label="C", text=r"$2f_s$"),
                Option(label="D", text=r"$\frac{f_s}{4}$"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                r"正确选项是$\frac{f_s}{2}$。采样后频谱以 $f_s$ 为周期重复，"
                r"基带只占据从零到折叠频率的区间，因此无混叠可保留的最高"
                r"频率是 $\frac{f_s}{2}$。"
            ),
            difficulty="easy",
            source_ids=[source_id],
        ),
        Item(
            id="demo-aliasing-q3",
            concept_ids=["c-anti-alias-filter"],
            kind="single_choice",
            stem="为抑制混叠，模拟前端通常采取什么措施？",
            options=[
                Option(
                    label="A",
                    text=r"采样前用低通滤波器把信号带宽限制在 $\frac{f_s}{2}$ 以下",
                ),
                Option(label="B", text="采样后把采样率提高一倍"),
                Option(label="C", text="在采样器前加入高通滤波器"),
                Option(label="D", text="把量化位数降低"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                r"正确选项是采样前用低通滤波器把信号带宽限制在 "
                r"$\frac{f_s}{2}$ 以下。抗混叠滤波器在采样前去掉高于折叠"
                r"频率的分量，使采样后的频谱副本不再重叠；采样后再滤波"
                r"无法挽回已经折叠的信息。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-aliasing-q4",
            concept_ids=["c-aliasing-observation"],
            kind="numeric",
            stem=(
                "某正弦信号频率为 $3$ kHz，以 $5$ kHz 的采样频率采样。"
                "忽略相位，采样后观测到的混叠频率是多少 kHz？"
            ),
            answer=Answer(value=2.0, tolerance=0.0),
            explanation=(
                r"以 5 kHz 采样时，3 kHz 分量位于折叠频率 2.5 kHz 之上，"
                r"混叠频率为 $\vert{}3-5\vert{}$ kHz，即 2 kHz。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-aliasing-q5",
            concept_ids=["c-aliasing"],
            kind="short_answer",
            stem="什么是混叠？为什么它一旦发生就无法用后续滤波完全消除？",
            answer=Answer(
                text=(
                    "混叠是采样后相邻频谱副本重叠、高频分量折叠到低频位置"
                    "的现象；折叠后的分量与原有低频分量在频域上重合，"
                    "后续滤波器无法区分二者。"
                )
            ),
            explanation=(
                "混叠是采样后相邻频谱副本重叠、高频分量折叠到低频位置"
                "的现象；折叠后的分量与原有低频分量在频域上重合，"
                "后续滤波器无法区分二者。因此必须在采样前限制带宽。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-aliasing-q6",
            concept_ids=["c-anti-alias-filter"],
            kind="short_answer",
            stem="列举两种抑制或避免混叠的工程措施。",
            answer=Answer(
                text=(
                    "采样前使用抗混叠低通滤波器限制信号带宽；"
                    "提高采样频率使其严格大于信号最高频率的两倍。"
                )
            ),
            explanation=(
                "常用措施有两条：采样前使用抗混叠低通滤波器限制信号"
                "带宽；提高采样频率使其严格大于信号最高频率的两倍。"
                "前者从源头去掉会折叠的分量，后者让频谱副本之间留出间隔。"
            ),
            difficulty="easy",
            source_ids=[source_id],
        ),
    ]

    figure = FigureSpec(
        id="fig-aliasing-overlap",
        kind="plot",
        title="欠采样时的频谱重叠",
        caption=(
            "采样频率低于两倍最高频率时，相邻频谱副本在基带内重叠，"
            "重叠区的高频分量折叠到低频。"
        ),
        points=[
            (-13.0, 0.0),
            (-10.0, 1.0),
            (-7.0, 0.0),
            (-5.0, 1.0),
            (-2.0, 0.0),
            (0.0, 1.0),
            (3.0, 0.0),
            (5.0, 1.0),
            (8.0, 0.0),
            (10.0, 1.0),
            (13.0, 0.0),
        ],
        x_label="频率 / kHz",
        y_label="相对幅度",
        source_ids=[source_id],
    )

    section = Section(
        id=f"sec-{spec_id}",
        title="抽样与重建 · 混叠",
        concept_ids=[concept.id for concept in concepts],
        blocks=[
            ProseBlock(
                text=(
                    "上一课表明采样会把频谱搬移；当搬移后的副本相互重叠时，"
                    "就出现混叠。本课讨论混叠的形成、折叠频率，以及采样前"
                    "抗混叠滤波这一根本抑制手段。"
                )
            ),
            FigureBlock(figure_id=figure.id),
            *[ItemBlock(item_id=item.id) for item in items],
        ],
    )

    return ReviewSpec(
        id=spec_id,
        kb_ids=[DEMO_KB],
        language="zh",
        title="抽样与重建 · 混叠",
        plan=_plan(),
        concepts=concepts,
        sections=[section],
        figures=[figure],
        items=items,
        sources={source.id: source},
    )


def _reconstruction_spec() -> ReviewSpec:
    spec_id = "demo-reconstruction"
    source_id = f"demo:{spec_id}"
    source = _source(
        spec_id,
        "自编样课：理想低通重建等价于 sinc 内插，"
        "零阶保持则带来 sinc 型孔径衰减。",
    )

    concepts = [
        Concept(
            id="c-ideal-reconstruction",
            name="理想重建",
            aliases=["sinc 内插"],
            definition=(
                "用理想低通滤波器从采样信号的频谱副本中取出基带副本，"
                "等效于在时域用 sinc 函数内插。"
            ),
            formulas=[
                Formula(
                    latex=(
                        r"x_r(t)=\sum_{n=-\infty}^{\infty}x[n]"
                        r"\operatorname{sinc}\left(\frac{t-nT_s}{T_s}\right)"
                    ),
                    conditions="采样满足奈奎斯特条件，重建滤波器为理想低通",
                    variables={
                        "$x_r(t)$": "重建后的连续信号",
                        "$x[n]$": "第 n 个采样值",
                    },
                    source_ids=[source_id],
                )
            ],
            difficulty="medium",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="理想重建是采样值与移位 sinc 核的叠加。",
        ),
        Concept(
            id="c-reconstruction-filter",
            name="重建滤波器",
            definition=(
                "接在采样器之后的低通滤波器，截止频率取折叠频率，"
                "用于选出基带频谱并抑制高频副本。"
            ),
            formulas=[
                Formula(
                    latex=(
                        r"H_r(j\Omega)=T_s,\quad "
                        r"\vert{}\Omega\vert{} \lt \frac{\Omega_s}{2}"
                    ),
                    conditions="其余频率取零，采样满足奈奎斯特条件",
                    variables={r"$\Omega_s$": "采样角频率 / rad/s"},
                    source_ids=[source_id],
                )
            ],
            difficulty="medium",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="重建滤波器在频域选出基带副本。",
        ),
        Concept(
            id="c-zero-order-hold",
            name="零阶保持",
            definition="在每个采样时刻把样值保持一个采样周期，形成阶梯状连续信号的重建方式。",
            formulas=[
                Formula(
                    latex=r"h_0(t)=1,\quad 0\le t\lt T_s",
                    conditions="其余时间为零",
                    variables={"$T_s$": "保持时间 / s"},
                    source_ids=[source_id],
                )
            ],
            difficulty="medium",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="零阶保持把每个样值维持一个采样周期。",
        ),
        Concept(
            id="c-aperture-effect",
            name="孔径效应",
            definition=(
                "零阶保持的频率响应带有 sinc 型幅度衰减，使通带内高频"
                "分量被压低，需要补偿滤波器校正。"
            ),
            formulas=[
                Formula(
                    latex=(
                        r"H_0(j\Omega)=T_s e^{-j\Omega T_s/2}"
                        r"\operatorname{sinc}\left(\frac{\Omega T_s}{2\pi}\right)"
                    ),
                    conditions="零阶保持，保持时间为 $T_s$",
                    variables={r"$H_0(j\Omega)$": "零阶保持的频率响应"},
                    source_ids=[source_id],
                )
            ],
            difficulty="hard",
            knowledge_type="concept",
            coverage="kb",
            source_ids=[source_id],
            summary_one_line="零阶保持的 sinc 衰减造成通带高频损失。",
        ),
    ]

    items = [
        Item(
            id="demo-reconstruction-q1",
            concept_ids=["c-reconstruction-filter"],
            kind="single_choice",
            stem="在采样满足奈奎斯特条件时，理想重建使用的低通滤波器截止频率应取多少？",
            options=[
                Option(label="A", text=r"折叠频率 $\frac{f_s}{2}$"),
                Option(label="B", text=r"$f_s$"),
                Option(label="C", text=r"$2f_s$"),
                Option(label="D", text=r"任意大于 $f_s$ 的频率"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                r"正确选项是折叠频率 $\frac{f_s}{2}$。理想重建滤波器需要"
                r"取出基带副本并抑制所有搬移副本，因此截止频率取在相邻"
                r"副本开始之前，即折叠频率处。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-reconstruction-q2",
            concept_ids=["c-ideal-reconstruction"],
            kind="single_choice",
            stem="理想重建在时域等效于什么运算？",
            options=[
                Option(label="A", text="用 sinc 内插核把各采样值叠加"),
                Option(label="B", text="对采样值做线性插值"),
                Option(label="C", text="对采样值取平均"),
                Option(label="D", text="把采样值保持一个周期"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                "正确选项是用 sinc 内插核把各采样值叠加。理想低通的"
                "冲激响应是 sinc 函数，频域相乘对应时域卷积，于是重建"
                "信号等于各采样值与移位 sinc 核的加权和。"
            ),
            difficulty="easy",
            source_ids=[source_id],
        ),
        Item(
            id="demo-reconstruction-q3",
            concept_ids=["c-aperture-effect"],
            kind="single_choice",
            stem="零阶保持器的频率响应具有什么特点？",
            options=[
                Option(
                    label="A",
                    text="带有 sinc 型幅度衰减和半个采样周期的线性相位延迟",
                ),
                Option(label="B", text="理想砖墙低通，通带内完全平坦"),
                Option(label="C", text="只有高频增益，没有低频分量"),
                Option(label="D", text="幅度恒定且相位为零"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                "正确选项是带有 sinc 型幅度衰减和半个采样周期的线性"
                "相位延迟。零阶保持的冲激响应是宽度为 $T_s$ 的矩形，"
                r"其傅里叶变换为 $T_s e^{-j\Omega T_s/2}"
                r"\operatorname{sinc}\left(\frac{\Omega T_s}{2\pi}\right)$，"
                "幅度按 sinc 规律下降，相位对应半个采样周期的延迟。"
            ),
            difficulty="hard",
            source_ids=[source_id],
        ),
        Item(
            id="demo-reconstruction-q4",
            concept_ids=["c-aperture-effect"],
            kind="single_choice",
            stem="与理想重建相比，零阶保持输出为什么还需要补偿滤波器？",
            options=[
                Option(
                    label="A",
                    text="因为 sinc 型幅度响应在通带内逐渐下降，使高频分量被衰减",
                ),
                Option(label="B", text="因为零阶保持会完全删除基带频谱"),
                Option(label="C", text="因为零阶保持把采样率提高了一倍"),
                Option(label="D", text="因为零阶保持不产生任何延迟"),
            ],
            answer=Answer(choice_index=0),
            explanation=(
                "正确选项是因为 sinc 型幅度响应在通带内逐渐下降，"
                "使高频分量被衰减。零阶保持不是理想低通，通带边缘的"
                "增益低于中心频率；补偿滤波器需要提供近似相反的幅度"
                "提升，以校正孔径效应。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
        Item(
            id="demo-reconstruction-q5",
            concept_ids=["c-ideal-reconstruction"],
            kind="short_answer",
            stem="写出理想重建的时域内插表达式，并说明其中 sinc 核的作用。",
            answer=Answer(
                text=(
                    r"理想重建为 $x_r(t)=\sum_{n=-\infty}^{\infty}x[n]"
                    r"\operatorname{sinc}\left(\frac{t-nT_s}{T_s}\right)$，"
                    r"其中 sinc 核在每个采样时刻取值为一、在其他采样时刻"
                    r"取值为零，从而精确穿过所有样点。"
                )
            ),
            explanation=(
                r"把采样信号送入截止频率为折叠频率的理想低通滤波器，"
                r"就得到理想重建为 $x_r(t)=\sum_{n=-\infty}^{\infty}x[n]"
                r"\operatorname{sinc}\left(\frac{t-nT_s}{T_s}\right)$，"
                r"其中 sinc 核在每个采样时刻取值为一、在其他采样时刻"
                r"取值为零，从而精确穿过所有样点。"
            ),
            difficulty="hard",
            source_ids=[source_id],
        ),
        Item(
            id="demo-reconstruction-q6",
            concept_ids=["c-aperture-effect"],
            kind="short_answer",
            stem="零阶保持的频率响应为什么会引入孔径效应？",
            answer=Answer(
                text=(
                    r"零阶保持的冲激响应是宽度为 $T_s$ 的矩形，"
                    r"其傅里叶变换为 sinc 型函数，幅度随频率升高而下降，"
                    r"因此通带内高频分量被额外衰减，形成孔径效应。"
                )
            ),
            explanation=(
                r"零阶保持把每个样值保持一个采样周期，其冲激响应是"
                r"宽度为 $T_s$ 的矩形，其傅里叶变换为 sinc 型函数，"
                r"幅度随频率升高而下降，因此通带内高频分量被额外衰减，"
                r"形成孔径效应。"
            ),
            difficulty="medium",
            source_ids=[source_id],
        ),
    ]

    section = Section(
        id=f"sec-{spec_id}",
        title="抽样与重建 · 重建与零阶保持",
        concept_ids=[concept.id for concept in concepts],
        blocks=[
            ProseBlock(
                text=(
                    "采样只保留了离散时刻的信息，恢复连续信号还需要重建。"
                    "本课比较理想 sinc 内插与零阶保持：前者是频域的理想"
                    "选通，后者是工程中最常见的阶梯输出，并会带来孔径效应。"
                )
            ),
            *[ItemBlock(item_id=item.id) for item in items],
        ],
    )

    return ReviewSpec(
        id=spec_id,
        kb_ids=[DEMO_KB],
        language="zh",
        title="抽样与重建 · 重建与零阶保持",
        plan=_plan(),
        concepts=concepts,
        sections=[section],
        figures=[],
        items=items,
        sources={source.id: source},
    )


def build_demo_specs() -> list[ReviewSpec]:
    """Build the three self-authored demo specs in course order."""
    return [_sampling_spec(), _aliasing_spec(), _reconstruction_spec()]
