import UIKit
import SwiftUI
import AsyncDisplayKit
import Display

public class ApplicationStatusBarHost: StatusBarHost {
    private let application = UIApplication.shared
    
    public var isApplicationInForeground: Bool {
        switch self.application.applicationState {
        case .background:
            return false
        default:
            return true
        }
    }
    
    public var statusBarFrame: CGRect {
        return self.application.statusBarFrame
    }
    public var statusBarStyle: UIStatusBarStyle {
        get {
            return self.application.statusBarStyle
        } set(value) {
            self.setStatusBarStyle(value, animated: false)
        }
    }
    
    public func setStatusBarStyle(_ style: UIStatusBarStyle, animated: Bool) {
        if self.shouldChangeStatusBarStyle?(style) ?? true {
            self.application.internalSetStatusBarStyle(style, animated: animated)
        }
    }
    
    public var shouldChangeStatusBarStyle: ((UIStatusBarStyle) -> Bool)?
    
    public func setStatusBarHidden(_ value: Bool, animated: Bool) {
        self.application.internalSetStatusBarHidden(value, animation: animated ? .fade : .none)
    }
    
    // No public API exposes the system keyboard's window or view, so the Playground does not look for them.
    public var keyboardWindow: UIWindow? {
        return nil
    }
    
    public var keyboardView: UIView? {
        return nil
    }
}
