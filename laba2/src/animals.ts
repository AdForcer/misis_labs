import type { Pet } from "./pet.js";

export abstract class Animal implements Pet {
  readonly #name: string;
  #age: number;

  constructor(name: string, age: number) {
    this.#name = name;
    this.#age = age;
  }

  getName(): string {
    return this.#name;
  }

  getAge(): number {
    return this.#age;
  }

  happyBirthday(): void {
    this.#age++;
  }

  abstract getAgeInHumanYears(): number;
  abstract express(): void;
}

export class Parrot extends Animal {
  override getAgeInHumanYears(): number {
    return this.getAge() * 5;
  }

  override express(): void {
    console.log(`${this.getName()}: "Hello!"`);
    console.log(String.raw`   \
   (o>
\\_//)
 \_/_)
  _|_`);
  }
}

export class Turtle extends Animal {
  override getAgeInHumanYears(): number {
    const age = this.getAge();
    return age <= 0 ? 0 : 15 + (age - 1) * 2;
  }

  override express(): void {
    console.log(String.raw`  _____     ____
 /      \  |  o |
|        |/ ___\|
|_________/
|_|_| |_|_|`);
  }
}
