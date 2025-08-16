from mcdreforged.api.all import *
import json

def tellraw_arg(args: list) -> str:
    """
    Concatenate a tellraw command.
    Args:
        target (str): The player or selector to send the tellraw to.
        args (list): A list of dict objects representing tellraw JSON components.
    Returns:
        str: The tellraw command string.
    """
    return f'{json.dumps(args, ensure_ascii=False)}'

PLUGIN_METADATA = {
    'id': 'gobang',
    'version': '1.0.0',
    'name': 'Gobang',
    'description': 'A simple gobang (五子棋) plugin for MCDR',
    'author': 'GitHub Copilot'
}

BOARD_SIZE = 16
BLACK = '宗'
WHITE = '〇'
EMPTY = '十'
GREEN = '§a'
RESET = '§r'

class GobangGame:
    def __init__(self):
        self.players = []
        self.board = [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.turn = 0  # 0: black, 1: white
        self.last_move = None  # (x, y)
        self.active = False

    def reset(self):
        self.__init__()

    def join(self, player):
        if player not in self.players and len(self.players) < 2:
            self.players.append(player)
            return True
        return False

    def current_player(self):
        if len(self.players) < 2:
            return None
        return self.players[self.turn]

    def other_player(self):
        if len(self.players) < 2:
            return None
        return self.players[1 - self.turn]

    def place(self, x, y):
        if self.board[y][x] != EMPTY:
            return False
        self.board[y][x] = BLACK if self.turn == 0 else WHITE
        self.last_move = (x, y)
        self.turn = 1 - self.turn
        return True

    def render(self):
        lines = []
        # Header
        if len(self.players) == 2:
            black_name = self.players[0]
            white_name = self.players[1]
            if self.turn == 0:
                black_name = f'{GREEN}{black_name}{RESET}'
            else:
                white_name = f'{GREEN}{white_name}{RESET}'
            lines.append(f'{black_name} <=> {white_name}')
        else:
            lines.append('等待玩家加入...')
        # Board
        for y in range(BOARD_SIZE):
            tellraw_line = []
            for x in range(BOARD_SIZE):
                cell = self.board[y][x]
                if self.last_move == (x, y):
                    tellraw_line.append({
                        "text": cell,
                        "color": "green"
                    })
                elif cell == EMPTY:
                    tellraw_line.append({
                        "text": f"{EMPTY}",
                        "clickEvent": {
                            "action": "suggest_command",
                            "value": f"@gobang {x} {y}"
                        },
                        "color": "gray"
                    })
                else:
                    tellraw_line.append({
                        "text": cell,
                        "color": "white"
                    })
                # Combine the row as a tellraw command string
            lines.append(tellraw_arg(tellraw_line))
        return lines

gobang_game = GobangGame()

def on_load(server: PluginServerInterface, old):
    server.register_help_message('五子棋', '开始一局五子棋')
    server.register_help_message('加入', '加入五子棋对局')
    server.register_help_message('棋盘', '显示当前棋盘')
    server.register_command(
        Literal("@gobang")
            .then(
                Text("x")
                    .then(
                        Text("y")
                            .runs(
                                lambda src,
                                ctx: handle_gobang_cmd(
                                    src,
                                    ctx.get('x'),
                                    ctx.get('y')
                                )
                            )
                        )
            )
    )

@new_thread('gobang')
def handle_gobang_cmd(src: CommandSource, x: str, y: str):
    x=int(x)
    y=int(y)
    server = src.get_server()
    if not gobang_game.active or len(gobang_game.players) < 2:
        server.tell(src.player, '五子棋对局未开始或人数不足')
        return
    if src.player != gobang_game.current_player():
        server.tell(src.player, '还没轮到你下棋')
        return
    if not (0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE):
        server.tell(src.player, '坐标超出棋盘范围')
        return
    if gobang_game.board[y][x] != EMPTY:
        server.tell(src.player, '该位置已有棋子')
        return
    gobang_game.place(x, y)
    for line in gobang_game.render():
        server.execute(f"tellraw @a {line}")

@new_thread('gobang')
def on_player_message(server: PluginServerInterface, msg: Info):
    content = msg.content.strip()
    player = msg.player
    if content == '五子棋':
        gobang_game.reset()
        gobang_game.active = True
        gobang_game.join(player)
        server.say('发送“加入”即可加入五子棋对局')
    elif content == '加入':
        if not gobang_game.active:
            server.tell(player, '请先发送“五子棋”开启对局')
            return
        if gobang_game.join(player):
            server.say(f'{player} 加入了五子棋对局')
            if len(gobang_game.players) == 2:
                for line in gobang_game.render():
                    server.execute(f"tellraw @a {line}")
        else:
            server.tell(player, '无法加入，可能人数已满或已加入')
    elif content == '棋盘':
        if not gobang_game.active or len(gobang_game.players) < 2:
            server.tell(player, '五子棋对局未开始或人数不足')
            return
        for line in gobang_game.render():
            server.execute(f"tellraw @a {line}")
    elif content == '不玩了':
        if gobang_game.active and player in gobang_game.players:
            server.say(f'{player} 结束了五子棋对局，棋盘已重置')
            gobang_game.reset()
            gobang_game.active = False
        elif gobang_game.active:
            server.tell(player, '只有参与对局的玩家才能结束对局')
        else:
            server.tell(player, '当前没有正在进行的五子棋对局')

def on_info(server: PluginServerInterface, info: Info):
    if info.is_player and info.content:
        on_player_message(server, info)