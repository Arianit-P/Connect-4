import numpy as np
import pygame
import sys
import math
import random
import time

BLUE = (0, 0, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)

ROW_COUNT = 6
COLUMN_COUNT = 7

PLAYER = 0
AI = 1

EMPTY = 0
PLAYER_PIECE = 1
AI_PIECE = 2

GROUP_LENGTH = 4
SQUARESIZE = 100

DEPTH = 6

# Här bestämmer vi hur många noder djupt som alpa bete pruning algoritmen ska söka,
# ju djupare desto bättre men också långsammare.
DEPTH = 6

# Pruningen fungerar bäst när vi utforskar de bästa kolumnerna först så att de sämre grenarna kan uteslutas,
# För att optimera pruningen använder vi en kolumnordning som proriterar en ordning av kolumner vi undersöker under pruningen.
# Denna specifika ordning är inspirerad från denna repository: "https://github.com/tyleroneil72/connect-four-mini-max"
COLUMN_ORDER = [3, 2, 4, 1, 5, 0, 6]

# För att undvika den expontionella kostnaden med redundanta och repeterade speltillstånd används en transposition table.
# Den håller tidigare beräknade speltillstånd för att slippa beräkna om dem om de dyker upp igen.
transposition_table = {}

def create_board():
    return np.zeros((ROW_COUNT, COLUMN_COUNT))

def drop_piece(board, row, col, piece):
    board[row][col] = piece

def is_valid_spot(board, col):
    return board[ROW_COUNT-1][col] == 0

def get_empty_row(board, col):
    for r in range(ROW_COUNT):
        if board[r][col] == 0:
            return r

def winning_move(board, piece):
    # här checkar vi om det finns 4 i rad (horisontellt)
    for r in range(ROW_COUNT):
        for c in range(COLUMN_COUNT-3):
            if board[r][c] == piece and board[r][c+1] == piece and board[r][c+2] == piece and board[r][c+3] == piece:
                return True

    # här checkar vi om det finns 4 i rad (veritkalt)
    for c in range(COLUMN_COUNT):
        for r in range(ROW_COUNT-3):
            if board[r][c] == piece and board[r+1][c] == piece and board[r+2][c] == piece and board[r+3][c] == piece:
                return True

    # här checkar vi om det finns 4 i rad (diagonalt - /)
    for c in range(COLUMN_COUNT-3):
        for r in range(ROW_COUNT-3):
            if board[r][c] == piece and board[r+1][c+1] == piece and board[r+2][c+2] == piece and board[r+3][c+3] == piece:
                return True

   # här checkar vi om det finns 4 i rad (diagonalt - \)
    for c in range(COLUMN_COUNT-3):
        for r in range(3, ROW_COUNT):
            if board[r][c] == piece and board[r-1][c+1] == piece and board[r-2][c+2] == piece and board[r-3][c+3] == piece:
                return True
    
    return False

# Här är en funktion som räknar ut ett 'score' för en grupp med 4 rutor är.
# det är en heurustik som tar fram en poäng baserat på hur många av AI:s och spelarens brickor som är lagda i grupper samt hur många tomma platser som finns.
# ju högre värde desto bättre för Ai:n
def evaluate_group(group, piece):
    score = 0
    op_piece = PLAYER_PIECE if piece == AI_PIECE else AI_PIECE
    
    # 4 i rad, winnardraget ger 1000 poäng
    if group.count(piece) == 4: 
        score += 1000  
    # 3 / 4 av AI:ns brickor ger 20 poäng
    elif group.count(piece) == 3 and group.count(EMPTY) == 1: 
        score += 20  
    # 2 / 4 av AI:ns brickor ger 5 poäng
    elif group.count(piece) == 2 and group.count(EMPTY) == 2:
        score += 5  

    # sen måste vi också ta hänsyn till motståndarens drag
    # om motståndaren får 3 / 4 av hans brickor så straffar vi poänget med -80
    if group.count(op_piece) == 3 and group.count(EMPTY) == 1:
        score -= 80
    # om motståndaren får 2 / 4 av hans brickor så straffar vi poänget med -10
    elif group.count(op_piece) == 2 and group.count(EMPTY) == 2:
        score -= 10

    return score

# Denna funktion används för att få fram ett poängvärde för hela spelbrädan genom att räkna ut alla möjliga grupper
# (horisontella, vertikala och diagonala) och summera deras poäng för en totalsumma.
# detta är en heurustik som avgör hur bra en position i algoritmen är, så att man kan avgöra vilken nod som är bäst/sämst.
def evaluate_position(board, piece):
    score = 0

    # Här ger vi bonuspoäng om det finns brickor i mittenkolumnen då det är mer strategiskt fördelaktigt.
    array_center = [int(i) for i in list(board[:, COLUMN_COUNT//2])]
    center_pieces = array_center.count(piece)
    score += center_pieces * 6

    # här beräknar vi alla horisontella gruppers poäng i spelbrädan
    for r in range(ROW_COUNT):
        array_row = [int(i) for i in list(board[r,:])]
        for c in range(COLUMN_COUNT-3):
            group = array_row[c:c+GROUP_LENGTH]
            score += evaluate_group(group, piece)

    # här beräknar vi alla vertikala gruppers poäng i spelbrädan
    for c in range(COLUMN_COUNT):
        array_col = [int(i) for i in list(board[:,c])]
        for r in range(ROW_COUNT-3):
            group = array_col[r:r+GROUP_LENGTH]
            score += evaluate_group(group, piece)

    # här beräknar vi alla diagonala (/) gruppers poäng i spelbrädan
    for r in range(ROW_COUNT-3):
        for c in range(COLUMN_COUNT-3):
            group = [board[r+i][c+i] for i in range(GROUP_LENGTH)]
            score += evaluate_group(group, piece)

    # här beräknar vi alla diagonala (\) gruppers poäng i spelbrädan
    for r in range(ROW_COUNT-3):
        for c in range(COLUMN_COUNT-3):
            group = [board[r+3-i][c+i] for i in range(GROUP_LENGTH)]
            score += evaluate_group(group, piece)
            
    # bonuspoäng om strategiska kombinationer av hot finns (t.ex. dubbelhot).
    score += detect_threats(board, piece)

    return score

# en viktig strategi är att skapa flera hot samtidigt som är omöjliga att blockera,
# därför har vi en heurustikfunktion som hittar sådana hot och ger dem bonuspoäng för det.
def detect_threats(board, piece):
    score = 0
    op_piece = PLAYER_PIECE if piece == AI_PIECE else AI_PIECE
    
    # här checkar vi för dubbelhot
    for c in range(COLUMN_COUNT):
        for r in range(ROW_COUNT):
            if board[r][c] != EMPTY:
                continue
                
            board[r][c] = piece
            
            winning_move = 0
            
            # räkna ut antalet möjliga 4 i rad kombinationer vi kan få om vi skulle placera en bricka i den nuvarande position
            for i in range(max(0, c-3), min(c+1, COLUMN_COUNT-3)):
                group = [board[r][i+j] for j in range(4)]
                if group.count(piece) == 4:
                    winning_move += 1
            
            if r >= 3:
                group = [board[r-i][c] for i in range(4)]
                if group.count(piece) == 4:
                    winning_move += 1
                    
            for i in range(4):
                if 0 <= r-i < ROW_COUNT and 0 <= c-i < COLUMN_COUNT and r-i+3 < ROW_COUNT and c-i+3 < COLUMN_COUNT:
                    group = [board[r-i+j][c-i+j] for j in range(4)]
                    if group.count(piece) == 4:
                        winning_move += 1
            
            for i in range(4):
                if 0 <= r+i-3 < ROW_COUNT and 0 <= c-i < COLUMN_COUNT and r+i < ROW_COUNT and c-i+3 < COLUMN_COUNT:
                    group = [board[r+i-j][c-i+j] for j in range(4)]
                    if group.count(piece) == 4:
                        winning_move += 1
            
            board[r][c] = EMPTY
            
            # Här ger vi en stor bonuspoäng om dubbelhot upptäcks då dem är omöjliga att blockera.
            if winning_move > 1:
                score += 500
    
    return score


def has_reached_End_Game(board):
    return winning_move(board, PLAYER_PIECE) or winning_move(board, AI_PIECE) or len(get_valid_col(board)) == 0


# här returnerar vi en lista med alla kolumner som är giltiga att placera en bricka för,
# dock så returnerar vi den i den specfika strategiska ordningen definerad i COLUMN_ORDER som 
# optimiserar algoritmens pruning, inspirerad från repositoryn refererad ovanför "COLUMN_ORDER" 
def get_valid_col(board):
    valid_locations = []
    for col in COLUMN_ORDER:
        if is_valid_spot(board, col):
            valid_locations.append(col)
    
    return valid_locations


# här är själva minmax-algoritmen med alpha beta pruning som AIn kommer att använda för att hitta noden som representerar det bästa draget.
# den söker rekursivt genom hela spelets träd (komibnationer av drag) upp till det sjätte djupet och använder vår heurustik för att utvärdera slutnodernas spelpositioner.
# därefter kan den i de noderna som representerar AIn välja draget som ger högst poäng och noderna som representerar motståndaren välja draget som ger lägst poäng,
# för att ta det bästa draget med en maximerad förväntan på motståndaren.
def minimax(board, depth, alpha, beta, maxPlayer):

    # här skapar vi en unik nyckel för den nuvarande spelbrädan. 
    board_key = tuple(map(tuple, board))
    key = (board_key, depth, maxPlayer)
    
    # vi kollar om vi redan räknat ut spelbrädan innan.
    if key in transposition_table:
        return transposition_table[key]
    
    valid_locations = get_valid_col(board)
    is_terminal = has_reached_End_Game(board)
    
    # här har vi vårt basfall när vi har nått maxdjupet eller en nod som avslutar spelet, d.v.s. vinst, förlust eller oavgjort.
    if depth == 0 or is_terminal:
        if is_terminal:
            if winning_move(board, AI_PIECE):
                res = (None, 1000000)  #här vinner AI
            elif winning_move(board, PLAYER_PIECE):
                res = (None, -1000000)  #här förlorar AI
            else:
                res = (None, 0)  #här blir det oavgjort
        else:
            #här tar vi fram poängen för den nuvarande spelbrädan.
            res = (None, evaluate_position(board, AI_PIECE))
        
        transposition_table[key] = res
        return res
    
    # här maximerar vi AI:ns speltur genom att välja noden som ger högst poäng
    # där alpha i vårt fall representerar det bästa garanterade värdet för AI, och beta representerar bästa garanterade värdet för moståndaren
    if maxPlayer:
        val = -math.inf
        column = random.choice(valid_locations)
        for col in valid_locations:
            row = get_empty_row(board, col)
            b_copy = board.copy()
            drop_piece(b_copy, row, col, AI_PIECE)
            new_score = minimax(b_copy, depth-1, alpha, beta, False)[1]
            if new_score > val:
                val = new_score
                column = col
            alpha = max(alpha, val)

            # här hoppar vi över de grenar som inte påverkar resultatet då alpha >= beta
            # vilket innebär att en smart motståndare endå inte kommer att välja detta drag då ett bättre värde har hittats i en annan gren,
            # så vi "prunar" bort den branchen.
            if alpha >= beta:
                break
        
        res = (column, val)
        transposition_table[key] = res
        return res
    

    #här är det motståndarens tur och då kommer vi att välja noden med lägst poäng för att anta att motståndaren tar sin egna bästa drag. 
    else:
        val = math.inf
        column = random.choice(valid_locations)
        for col in valid_locations:
            row = get_empty_row(board, col)
            b_copy = board.copy()
            drop_piece(b_copy, row, col, PLAYER_PIECE)
            new_score = minimax(b_copy, depth-1, alpha, beta, True)[1]
            if new_score < val:
                val = new_score
                column = col
            beta = min(beta, val)
            # här gör vi också en pruning då alpha >= beta 
            if alpha >= beta:
                break
        
        res = (column, val)
        transposition_table[key] = res
        return res

def set_board(board):
    for c in range(COLUMN_COUNT):
        for r in range(ROW_COUNT):
            pygame.draw.rect(screen, BLUE, (c*SQUARESIZE, r*SQUARESIZE+SQUARESIZE, SQUARESIZE, SQUARESIZE))
            pygame.draw.circle(screen, BLACK, (int(c*SQUARESIZE+SQUARESIZE/2), int(r*SQUARESIZE+SQUARESIZE+SQUARESIZE/2)), RADIUS)
    
    for c in range(COLUMN_COUNT):
        for r in range(ROW_COUNT):      
            if board[r][c] == PLAYER_PIECE:
                pygame.draw.circle(screen, RED, (int(c*SQUARESIZE+SQUARESIZE/2), h-int(r*SQUARESIZE+SQUARESIZE/2)), RADIUS)
            elif board[r][c] == AI_PIECE: 
                pygame.draw.circle(screen, YELLOW, (int(c*SQUARESIZE+SQUARESIZE/2), h-int(r*SQUARESIZE+SQUARESIZE/2)), RADIUS)
    pygame.display.update()

board = create_board()
game_done = False
turn = random.randint(PLAYER, AI)

pygame.init()

w = COLUMN_COUNT * SQUARESIZE
h = (ROW_COUNT+1) * SQUARESIZE
size = (w, h)
RADIUS = int(SQUARESIZE/2 - 5)

screen = pygame.display.set_mode(size)
pygame.display.set_caption('Connect 4 - Optimized AI')
set_board(board)
pygame.display.update()

font = pygame.font.SysFont("monospace", 75)

while not game_done:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            sys.exit()

        if event.type == pygame.MOUSEMOTION:
            pygame.draw.rect(screen, BLACK, (0, 0, w, SQUARESIZE))
            posx = event.pos[0]
            if turn == PLAYER:
                pygame.draw.circle(screen, RED, (posx, int(SQUARESIZE/2)), RADIUS)

        pygame.display.update()

        if event.type == pygame.MOUSEBUTTONDOWN:
            pygame.draw.rect(screen, BLACK, (0, 0, w, SQUARESIZE))
            
            if turn == PLAYER:
                posx = event.pos[0]
                col = int(math.floor(posx/SQUARESIZE))

                if is_valid_spot(board, col):
                    row = get_empty_row(board, col)
                    drop_piece(board, row, col, PLAYER_PIECE)

                    if winning_move(board, PLAYER_PIECE):
                        label = font.render("You won!!", 1, RED)
                        screen.blit(label, (40, 10))
                        game_done = True

                    turn = (turn + 1) % 2
                    set_board(board)

    # här är det AI:ns tur att lägga en bricka
    if turn == AI and not game_done:
        # då så anropar vi minmax algoritmen för att ta fram det bästa draget
        col, minimax_score = minimax(board, DEPTH, -math.inf, math.inf, True)
        
        if is_valid_spot(board, col):
            row = get_empty_row(board, col)
            drop_piece(board, row, col, AI_PIECE)

            if winning_move(board, AI_PIECE):
                label = font.render("AI won!", 1, YELLOW)
                screen.blit(label, (40, 10))
                game_done = True

            turn = (turn + 1) % 2
            set_board(board)

    if game_done:
        pygame.time.wait(3000)