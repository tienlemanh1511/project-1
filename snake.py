import pygame
from time import sleep
from random import randint
direction='right'
pygame.init() 
screen= pygame.display.set_mode((602,602))
pygame.display.set_caption('Snake')
BLACK=(0,0,0)
GREEN=(0,200,0)
WHITE=(255,255,255)
RED=(255,0,0)
BLUE=(255, 255, 0)
clock=pygame.time.Clock()
# x,y con ran
snakes=[[5,6],[5,7]]
apple=[randint(0,19),randint(0,19)]
font_small = pygame.font.SysFont(None, 20) #[cite: 1]
font_big = pygame.font.SysFont(None, 30) #[cite: 1]
score= 0
can_run= True
pausing= False
while apple in snakes:
	apple=[randint(0,19),randint(0,19)]
running= True
while running:
	clock.tick(60)
	screen.fill(BLACK)
	tail_x= snakes[0][0]
	tail_y= snakes[0][1]
	pygame.draw.circle(screen,RED,(apple[0]*30+15,apple[1]*30+15),14,5)
	for event in pygame.event.get():
		if event.type==pygame.QUIT:
			running=False
		if event.type==pygame.KEYDOWN and can_run:
			if event.key==pygame.K_UP and direction!='down':
				direction='up'
				can_run=False
			elif event.key==pygame.K_DOWN and direction!='up':
				direction='down'
				can_run=False
			elif event.key==pygame.K_RIGHT and direction!='left':
				direction='right'
				can_run=False
			elif event.key==pygame.K_LEFT and direction!='right':
				direction='left'
				can_run=False
			elif event.key== pygame.K_SPACE and pausing==True:
				pausing= False
				direction='right'
				snakes=[[5,6],[5,7]]
				apple=[randint(0,19),randint(0,19)]
				score=0
	if snakes[-1][0]<0 or snakes[-1][0]>19 or snakes[-1][1]<0 or snakes[-1][1]>19:
		pausing=True
	for i in range(len(snakes)-1):
		if snakes[-1][0]==snakes[i][0] and snakes[-1][1]==snakes[i][1]:
			pausing= True
	if pausing==True:
		game_over_txt= font_big.render("NGU, score: "+str(score), True,BLUE )
		press_space_txt= font_big.render("press Space to continue", True, WHITE)
		screen.blit(game_over_txt,(50,210))
		screen.blit(press_space_txt,(50,240))
	score_txt= font_small.render('score:'+ str(score), True,WHITE)
	screen.blit(score_txt, (10, 10))

	if pausing== False:
		if direction=='right':
			snakes.append([snakes[-1][0]+1,snakes[-1][1]])
			snakes.pop(0)
			
		if direction=='left':
			snakes.append([snakes[-1][0]-1,snakes[-1][1]])
			snakes.pop(0)
			
		if direction=='up' :
			snakes.append([snakes[-1][0],snakes[-1][1]-1])
			snakes.pop(0)
			
		if direction=='down':
			snakes.append([snakes[-1][0],snakes[-1][1]+1])
			snakes.pop(0)
		sleep(0.07)	
	can_run= True
	if snakes[-1][0]==apple[0] and snakes[-1][1]==apple[1]:
		snakes.insert(0,[tail_x,tail_y])
		apple=[randint(0,19),randint(0,19)]
		score+=1
		while apple in snakes:
			apple=[randint(0,19),randint(0,19)]
	
	for snake in snakes:
		pygame.draw.rect(screen, GREEN, (snake[0]*30,snake[1]*30,30,30))
	pygame.display.flip()
pygame.quit()