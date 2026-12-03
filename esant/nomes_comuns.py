"""Prenomes frequentes no Brasil.

Usados para reconhecer nomes de pessoas que aparecem SEM rótulo no texto
("atendida pela filha Joana Oliveira Ramos"). Só disparam quando o
prenome vem com inicial maiúscula e seguido de outro nome capitalizado.
"""

PRENOMES = """
Adriana Adriano Alessandra Alexandre Alice Aline Amanda Ana Anderson André Andrea Andréa Andressa Ângela Antônia
Antônio Aparecida Arthur Augusto Beatriz Benedita Benedito Bernardo Bianca Bruna Bruno Caio Camila Carla Carlos
Carolina Caroline Cássio Catarina Cecília Célia Cícero Cláudia Cláudio Cleide Cristiane Cristina Daiane Daniel
Daniela Danilo Davi Débora Denise Diego Diogo Douglas Edson Eduarda Eduardo Elaine Eliana Eliane Elias Elisa
Elisângela Emanuel Emanuelle Enzo Érica Érika Fabiana Fábio Fabrício Fátima Felipe Fernanda Fernando Flávia Flávio
Francisca Francisco Gabriel Gabriela Gabriele Geraldo Gilberto Giovana Giovanna Gisele Guilherme Gustavo Heitor
Helena Hélio Henrique Hugo Igor Isabel Isabela Isabella Isadora Ivone Jaqueline Jéssica João Joana Joaquim Jorge
José Josefa Josiane Júlia Juliana Juliano Júlio Karina Kátia Larissa Laura Leandro Leonardo Letícia Lívia Lorena
Lorenzo Luana Lucas Lúcia Luciana Luciano Luís Luiz Luíza Luiza Manoel Manuel Manuela Marcela Marcelo Márcia
Márcio Marcos Margarida Maria Mariana Marina Mário Marisa Marta Mateus Matheus Maurício Mayara Michele Miguel
Milena Mônica Murilo Natália Nathalia Nicolas Nicole Osvaldo Otávio Patrícia Paula Paulo Pedro Priscila Rafael
Rafaela Raimunda Raimundo Raquel Regina Renan Renata Renato Ricardo Rita Roberta Roberto Rodrigo Rogério Ronaldo
Rosana Rosângela Rosemeire Rubens Samuel Sandra Sara Sebastião Sérgio Severino Silvana Silvia Sílvia Simone Sofia
Solange Sônia Sophia Suelen Tânia Tatiana Tereza Teresa Thaís Thiago Tiago Valdir Valéria Valentina Vanessa
Vera Vicente Vinícius Vitor Vítor Vitória Viviane Wagner Washington Wellington Wesley William Yasmin
""".split()
