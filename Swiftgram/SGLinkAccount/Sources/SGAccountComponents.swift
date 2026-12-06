import Foundation
import SwiftUI
import UIKit
import SGSwiftUI

// MARK: Zenlygram — the shared visual vocabulary of the paywall, the status screen and the link
// screen.
//
// Presentation only. Nothing here decides what is shown, what a button does or what a state means:
// every string arrives localized and every action arrives as a closure owned by the screen. The
// pieces exist so the three screens share one hierarchy — a grouped neutral surface, one accent,
// status that is told by symbol shape AND words, never by colour alone — and so every tappable row
// keeps at least a 44 pt target.
//
// iOS 13 is the floor: no `Label`, no `ScaledMetric`, no materials required for legibility. Text
// uses text styles only, so all of it follows Dynamic Type and wraps instead of clipping.

/// The deep brand blue behind a filled control's white label — the darker shade of the existing
/// palette, so the white label does not depend on a large-text contrast allowance at any Dynamic
/// Type size.
let sgAccountAccentFill = Color(hex: "0A5BD6")

/// The brand blue for text and symbols drawn ON a neutral surface: a step deeper in light mode and a
/// step lighter in dark mode, so footnote-sized accent text keeps 4.5:1 against the grouped surfaces
/// of either appearance.
let sgAccountAccentText = Color(UIColor { traits in
    if traits.userInterfaceStyle == .dark {
        return UIColor(red: 0x4A / 255.0, green: 0xA3 / 255.0, blue: 0xFF / 255.0, alpha: 1.0)
    }
    return UIColor(red: 0x0A / 255.0, green: 0x5B / 255.0, blue: 0xD6 / 255.0, alpha: 1.0)
})

/// Red for destructive text and symbols on a neutral surface: a deeper red in light mode, the
/// system red in dark mode.
private let sgAccountDestructiveText = Color(UIColor { traits in
    if traits.userInterfaceStyle == .dark {
        return UIColor.systemRed.resolvedColor(with: traits)
    }
    return UIColor(red: 0xD7 / 255.0, green: 0x00 / 255.0, blue: 0x15 / 255.0, alpha: 1.0)
})

private let sgAccountGroupCornerRadius: CGFloat = 14

private struct SGAccountSecondaryTextKey: EnvironmentKey {
    static let defaultValue: Color = .secondary
}

private struct SGAccountGroupedCardKey: EnvironmentKey {
    static let defaultValue: Bool = false
}

extension EnvironmentValues {
    /// Secondary text in the shared views. The system's, except where a cosmic screen — the paywall,
    /// the status screen — sets `SGAccountPalette.secondaryText` (the day ink by day, the system's at
    /// night). The link screen never sets it.
    var sgAccountSecondaryText: Color {
        get { return self[SGAccountSecondaryTextKey.self] }
        set { self[SGAccountSecondaryTextKey.self] = newValue }
    }

    /// Grouped blocks drawn as the cosmic design's cards (`SGAccountPalette`) instead of the system's
    /// grey: set by the paywall by day, and by the status screen night and day.
    var sgAccountGroupedCard: Bool {
        get { return self[SGAccountGroupedCardKey.self] }
        set { self[SGAccountGroupedCardKey.self] = newValue }
    }
}

/// The surface every grouped block sits on: one neutral step above the screen background, in light
/// and dark alike. Where a screen sets `sgAccountGroupedCard` it is the design's own card instead —
/// white by day, since the system's grey is no step at all above the pale sky, and the dark glass at
/// night. The paywall sets it by day only; the status screen, night and day.
struct SGAccountGroupBackground: ViewModifier {
    @Environment(\.sgAccountGroupedCard) private var groupedCard: Bool
    @Environment(\.colorScheme) private var colorScheme: ColorScheme

    func body(content: Content) -> some View {
        let card = SGAccountPalette(self.colorScheme)
        return content
            .background(
                Group {
                    if self.groupedCard {
                        RoundedRectangle(cornerRadius: sgAccountGroupCornerRadius, style: .continuous)
                            .fill(card.cardFill)
                            .overlay(
                                RoundedRectangle(cornerRadius: sgAccountGroupCornerRadius, style: .continuous)
                                    .stroke(card.cardStroke, lineWidth: 1)
                            )
                            .shadow(color: card.cardShadow, radius: 14, x: 0, y: 4)
                    } else {
                        RoundedRectangle(cornerRadius: sgAccountGroupCornerRadius, style: .continuous)
                            .fill(Color(.secondarySystemBackground))
                    }
                }
            )
    }
}

extension View {
    func sgAccountGrouped() -> some View {
        return self.modifier(SGAccountGroupBackground())
    }
}

/// A section title. VoiceOver's rotor lists it as a heading.
struct SGAccountSectionHeader: View {
    let title: String
    var font: Font = .headline
    var color: Color = .primary

    var body: some View {
        HStack {
            Text(title)
                .font(font)
                .foregroundColor(color)
                .fixedSize(horizontal: false, vertical: true)
                .accessibility(addTraits: .isHeader)
            Spacer(minLength: 0)
        }
    }
}

/// The one filled button of a screen. At least 50 pt tall, and the label wraps instead of clipping
/// at the accessibility text sizes. Dims itself when the enclosing button is disabled — except
/// while busy, when the spinner and the title ("Purchasing…") are the thing to read.
struct SGAccountPrimaryButtonLabel: View {
    @Environment(\.isEnabled) private var isEnabled: Bool

    let title: String
    var isBusy: Bool = false

    var body: some View {
        HStack(spacing: 8) {
            if isBusy {
                // The spinner sits on the brand fill in either appearance; the dark variant is the
                // light-on-dark one.
                SGAccountSpinner()
                    .environment(\.colorScheme, .dark)
                    .accessibility(hidden: true)
            }
            Text(title)
                .font(.headline)
                .multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, minHeight: 50)
        .padding(.horizontal, 16)
        .padding(.vertical, 4)
        .foregroundColor(.white)
        .background(
            RoundedRectangle(cornerRadius: sgAccountGroupCornerRadius, style: .continuous)
                .fill(sgAccountAccentFill)
        )
        .opacity(isEnabled || isBusy ? 1.0 : 0.5)
        .contentShape(RoundedRectangle(cornerRadius: sgAccountGroupCornerRadius, style: .continuous))
    }
}

/// A secondary action in a grouped list: symbol, title, optional explanation, and a trailing glyph
/// that says whether it opens a screen here (chevron) or leaves the app (arrow).
struct SGAccountActionRow: View {
    @Environment(\.sgAccountSecondaryText) private var secondaryText: Color

    enum Trailing {
        case none
        case chevron
        case external
    }

    let symbol: String
    let title: String
    var detail: String? = nil
    var trailing: Trailing = .chevron
    var isBusy: Bool = false
    var isEnabled: Bool = true
    /// Words carry the meaning ("Unlink This Device"); the red only repeats it.
    var isDestructive: Bool = false
    let action: () -> Void

    private var tint: Color {
        return isDestructive ? sgAccountDestructiveText : sgAccountAccentText
    }

    var body: some View {
        Button(action: action) {
            HStack(alignment: .center, spacing: 12) {
                Image(systemName: symbol)
                    .font(Font.body.weight(.medium))
                    .foregroundColor(tint)
                    .frame(minWidth: 28, minHeight: 28)
                    .accessibility(hidden: true)
                VStack(alignment: .leading, spacing: 2) {
                    Text(title)
                        .font(.body)
                        .foregroundColor(tint)
                        .fixedSize(horizontal: false, vertical: true)
                    if let detail {
                        Text(detail)
                            .font(.footnote)
                            .foregroundColor(secondaryText)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
                Spacer(minLength: 8)
                trailingView
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
            .frame(maxWidth: .infinity, minHeight: 52, alignment: .leading)
            .contentShape(Rectangle())
        }
        .buttonStyle(PlainButtonStyle())
        .disabled(!isEnabled)
        // A row that is busy is disabled too, but it is the one thing happening: keep it legible.
        .opacity(isEnabled || isBusy ? 1.0 : 0.5)
    }

    @ViewBuilder
    private var trailingView: some View {
        if isBusy {
            SGAccountSpinner()
                .accessibility(hidden: true)
        } else {
            switch trailing {
            case .none:
                EmptyView()
            case .chevron:
                Image(systemName: "chevron.right")
                    .font(Font.footnote.weight(.semibold))
                    .foregroundColor(.secondary)
                    .accessibility(hidden: true)
            case .external:
                Image(systemName: "arrow.up.right")
                    .font(Font.footnote.weight(.semibold))
                    .foregroundColor(.secondary)
                    .accessibility(hidden: true)
            }
        }
    }
}

/// A hairline between rows of one group, inset past the row symbol.
struct SGAccountRowDivider: View {
    var leadingInset: CGFloat = 56

    var body: some View {
        Divider()
            .padding(.leading, leadingInset)
    }
}

/// What a message next to the purchase options is. The tone picks a symbol of a DIFFERENT SHAPE for
/// each kind, so pending, done, informational and needs-attention are told apart without colour.
enum SGAccountNoticeTone: Equatable {
    case info
    case success
    case pending
    case warning

    var symbol: String {
        switch self {
        case .info:
            return "info.circle.fill"
        case .success:
            return "checkmark.circle.fill"
        case .pending:
            return "clock.fill"
        case .warning:
            return "exclamationmark.triangle.fill"
        }
    }

    var tint: Color {
        switch self {
        case .info:
            return .secondary
        case .success:
            return Color(.systemGreen)
        case .pending:
            return sgAccountAccentText
        case .warning:
            return Color(.systemOrange)
        }
    }
}

/// A localized message, an optional second line, and its tone. The screens decide all three; this
/// only carries them.
struct SGAccountNotice: Equatable {
    let text: String
    var detail: String? = nil
    let tone: SGAccountNoticeTone
}

struct SGAccountNoticeView: View {
    @Environment(\.sgAccountSecondaryText) private var secondaryText: Color

    let notice: SGAccountNotice

    var body: some View {
        HStack(alignment: .top, spacing: 10) {
            Image(systemName: notice.tone.symbol)
                .font(Font.subheadline.weight(.semibold))
                .foregroundColor(notice.tone.tint)
                .padding(.top, 1)
                .accessibility(hidden: true)
            VStack(alignment: .leading, spacing: 4) {
                Text(notice.text)
                    .font(notice.detail == nil ? Font.footnote : Font.subheadline)
                    .fontWeight(notice.detail == nil ? Font.Weight.regular : Font.Weight.medium)
                    .foregroundColor(.primary)
                    .multilineTextAlignment(.leading)
                    .fixedSize(horizontal: false, vertical: true)
                if let detail = notice.detail {
                    Text(detail)
                        .font(.footnote)
                        .foregroundColor(secondaryText)
                        .multilineTextAlignment(.leading)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
            Spacer(minLength: 0)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 12)
        .sgAccountGrouped()
        .accessibilityElement(children: .combine)
    }
}

/// The close glyph: a small filled circle, drawn inside a fixed 44 pt target the caller positions.
/// The glyph keeps a fixed size on purpose — it must never outgrow the target it sits in.
struct SGAccountCloseGlyph: View {
    var body: some View {
        Image(systemName: "xmark")
            .font(.system(size: 13, weight: .bold))
            .foregroundColor(.secondary)
            .frame(width: 30, height: 30)
            .background(
                Circle()
                    .fill(Color(.tertiarySystemFill))
            )
            .frame(width: 44, height: 44)
            .contentShape(Rectangle())
    }
}

/// A spinner that exists on iOS 13 as well as on iOS 14+.
struct SGAccountSpinner: View {
    var body: some View {
        if #available(iOS 14.0, *) {
            ProgressView()
        } else {
            SGAccountLegacySpinner()
        }
    }
}

struct SGAccountLegacySpinner: UIViewRepresentable {
    func makeUIView(context: Context) -> UIActivityIndicatorView {
        let view = UIActivityIndicatorView(style: .medium)
        view.startAnimating()
        return view
    }

    func updateUIView(_ uiView: UIActivityIndicatorView, context: Context) {
    }
}

/// The card colours of the grouped background (the paywall's palette, card part only: the Link screen
/// draws no hero, plans or stats strip).
struct SGAccountPalette {
    let isDark: Bool

    init(_ colorScheme: ColorScheme) {
        self.isDark = colorScheme == .dark
    }

    private static let ink = Color(hex: "17152F")
    private static let violet = Color(hex: "9B5CFF")

    var cardFill: Color { return self.isDark ? Color(hex: "14131F").opacity(0.92) : Color.white.opacity(0.96) }
    var cardStroke: Color { return self.isDark ? Color.white.opacity(0.08) : SGAccountPalette.ink.opacity(0.08) }
    /// By day a white card on a pale sky needs a lift; the dark glass has none.
    var cardShadow: Color { return self.isDark ? Color.clear : SGAccountPalette.violet.opacity(0.10) }
}
