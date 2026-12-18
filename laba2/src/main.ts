import { Parrot, Turtle } from "./animals.js";
import { Person } from "./person.js";

const kesha = new Parrot("Kesha", 2);
const zavala = new Turtle("Zavala", 4);
kesha.happyBirthday();

const jack = new Person("Jack", kesha);
const john = new Person("John");

jack.getPetInfo();
john.getPetInfo();
john.setPet(zavala);
john.getPetInfo();
