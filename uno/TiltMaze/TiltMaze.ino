#include <Arduino_LED_Matrix.h>

constexpr int Width = 12;
constexpr int Height = 8;
constexpr uint32_t MoveInterval = 145;
constexpr uint32_t RenderInterval = 45;
constexpr uint32_t BumpInterval = 300;

struct Position {
    int x;
    int y;
};

constexpr char Maze[Height][Width + 1] = {
    "############",
    "#S   #     #",
    "### ## ### #",
    "#   #  #   #",
    "# ### ## # #",
    "#     #  # #",
    "#####   ##G#",
    "############",
};

constexpr Position Start{1, 1};
constexpr Position Goal{10, 6};
ArduinoLEDMatrix matrix;
Position player = Start;
bool won = false;
uint32_t lastMove = 0;
uint32_t lastRender = 0;
uint32_t lastBump = 0U - BumpInterval;

void draw(uint32_t now) {
    uint8_t pixels[Height][Width] = {};
    if (won) {
        // Leave a check mark on screen until the player shakes to restart.
        pixels[4][3] = pixels[5][4] = pixels[6][5] = 1;
        pixels[5][6] = pixels[4][7] = pixels[3][8] = pixels[2][9] = 1;
    } else {
        for (int y = 0; y < Height; ++y) {
            for (int x = 0; x < Width; ++x) {
                pixels[y][x] = Maze[y][x] == '#';
            }
        }
        pixels[Goal.y][Goal.x] = (now / 350) % 2;
        pixels[player.y][player.x] = (now / 120) % 3 != 0;
    }
    matrix.renderBitmap(pixels, Height, Width);
}

void movePlayer(int command, uint32_t now) {
    if (command == 'X') {
        player = Start;
        won = false;
        lastMove = now;
        return;
    }
    if (won || now - lastMove < MoveInterval) return;

    Position next = player;
    switch (command) {
        case 'U': --next.y; break;
        case 'D': ++next.y; break;
        case 'L': --next.x; break;
        case 'R': ++next.x; break;
        default: return;
    }

    if (next.x < 0 || next.x >= Width || next.y < 0 || next.y >= Height ||
        Maze[next.y][next.x] == '#') {
        if (now - lastBump >= BumpInterval) {
            Serial.write('B');
            lastBump = now;
        }
        return;
    }

    player = next;
    won = player.x == Goal.x && player.y == Goal.y;
    if (won) Serial.write('W');
    lastMove = now;
}

void setup() {
    Serial.begin(115200);
    matrix.begin();
    draw(millis());
}

void loop() {
    uint32_t now = millis();
    while (Serial.available() > 0) {
        movePlayer(Serial.read(), now);
    }
    if (now - lastRender >= RenderInterval) {
        draw(now);
        lastRender = now;
    }
}
