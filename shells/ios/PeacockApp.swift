import SwiftUI
import UIKit

@main
struct PeacockShellApp: App {
    var body: some Scene { WindowGroup { ContentView() } }
}

struct ContentView: View {
    private let blush = Color(red: 1, green: 245.0 / 255, blue: 246.0 / 255)
    private let paper = Color(red: 1, green: 253.0 / 255, blue: 253.0 / 255)
    private let wine = Color(red: 72.0 / 255, green: 32.0 / 255, blue: 42.0 / 255)
    private let coral = Color(red: 1, green: 72.0 / 255, blue: 90.0 / 255)
    private let action = Color(red: 180.0 / 255, green: 35.0 / 255, blue: 64.0 / 255)

    @State private var output = "सूत्रं चालयितुम् सज्जम्"
    @State private var running = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    HStack(spacing: 12) {
                        if let url = Bundle.main.url(forResource: "peacock-mark", withExtension: "png"),
                           let data = try? Data(contentsOf: url),
                           let mark = UIImage(data: data) {
                            Image(uiImage: mark)
                                .resizable()
                                .scaledToFit()
                                .frame(width: 48, height: 48)
                                .accessibilityHidden(true)
                        }
                        Text("PEACOCK सूत्र")
                            .font(.title2.bold())
                            .foregroundStyle(wine)
                    }
                    Rectangle().fill(coral).frame(height: 2)
                    Text(output)
                        .font(.system(.body, design: .monospaced))
                        .foregroundStyle(wine)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .textSelection(.enabled)
                        .padding()
                        .background(paper, in: RoundedRectangle(cornerRadius: 16))
                }
                .padding()
            }
            .background(blush)
            .navigationTitle("PEACOCK सूत्र")
            .toolbar { Button("पुनः चालय", action: execute).disabled(running) }
            .tint(action)
            .onAppear(perform: execute)
        }
        .preferredColorScheme(.light)
    }

    private func execute() {
        guard !running else { return }
        running = true
        output = "चलति…"
        DispatchQueue.global(qos: .userInitiated).async {
            var nativeError: NSError?
            let data = PeacockRunner.run(withError: &nativeError)
            var text = String(decoding: data, as: UTF8.self)
            if let nativeError { text += "\n" + nativeError.localizedDescription }
            DispatchQueue.main.async {
                output = text
                running = false
            }
        }
    }
}
