import type { Pet } from "./pet.js";

export class Person {
  readonly #name: string;
  #pet: Pet | null;

  constructor(name: string, pet: Pet | null = null) {
    this.#name = name;
    this.#pet = pet;
  }

  setPet(pet: Pet | null): void {
    this.#pet = pet;
  }

  getPetInfo(): void {
    const pet = this.#pet;
    console.log("--------------------");
    if (pet === null) {
      console.log(`${this.#name} has no pet yet`);
    } else {
      console.log(`Pet for ${this.#name} is named ${pet.getName()}`);
      console.log(`Age: ${pet.getAge()} year(s), about ${pet.getAgeInHumanYears()} human years`);
      console.log("And it expresses itself like this:");
      pet.express();
    }
    console.log("--------------------");
  }
}
